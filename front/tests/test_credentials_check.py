"""The check of the owner's R2 credential (`python -m penguin_front check-credentials`, run by
`python -m penguin_deploy setup` before anything is given to Railway; README-details.md,
"Trying the owner's credential"): the front server's pair writes and deletes one small file
under the reserved prefix in each of its two buckets. Against the fake of R2, with the
credential limited as the owner's steps make it."""

import io

import pytest

from penguin_front import credentials_check
from r2_fake import FakeR2

FRONT_ID, FRONT_SECRET = "front-key-id", "front-secret-made-up"
ENDPOINT = "https://account.r2.example"
ENVIRON = {"PENGUIN_R2_ENDPOINT": ENDPOINT, "PENGUIN_R2_ACCESS_KEY_ID": FRONT_ID,
           "PENGUIN_R2_SECRET_ACCESS_KEY": FRONT_SECRET,
           "PENGUIN_STATE_BUCKET": "penguinslicer-state",
           "PENGUIN_LOG_BUCKET": "penguinslicer-log"}
AS_MADE = {FRONT_ID: (("penguinslicer-state", "penguinslicer-log"), True)}


def fake_r2(clock, scopes=AS_MADE, credentials=None):
    return FakeR2(clock, credentials or {FRONT_ID: FRONT_SECRET},
                  buckets=("penguinslicer-state", "penguinslicer-log"), scopes=scopes)


def check(clock, fake, environ=ENVIRON):
    out = io.StringIO()
    status = credentials_check.main([], environ=environ, stdout=out, stderr=io.StringIO(),
                                    clock=clock, transport=fake.transport())
    return status, out.getvalue()


def test_a_credential_as_the_owners_steps_make_it_passes_and_leaves_nothing(clock):
    fake = fake_r2(clock)
    status, said = check(clock, fake)
    assert status == 0, said
    assert said.splitlines() == [
        "ok: the front server's credential wrote and deleted a file in penguinslicer-state",
        "ok: the front server's credential wrote and deleted a file in penguinslicer-log",
        "the owner's R2 credential passed its check"]
    assert fake.keys("penguinslicer-state") == [] and fake.keys("penguinslicer-log") == []
    written = [path for method, path, *_ in fake.requests if method == "PUT"]
    assert len(written) == 2
    assert all(f"/{credentials_check.PREFIX}" in path for path in written)


def test_a_credential_limited_to_one_bucket_fails_naming_the_other(clock):
    fake = fake_r2(clock, {FRONT_ID: (("penguinslicer-state",), True)})
    status, said = check(clock, fake)
    assert status == 1
    assert "FAILED: the front server's credential could not write and delete in " \
           "penguinslicer-log (writing credential-check/" in said
    assert "R2 answered 403 AccessDenied" in said
    assert said.splitlines()[-1] == "the owner's R2 credential did NOT pass its check"


def test_a_read_only_credential_fails(clock):
    fake = fake_r2(clock, {FRONT_ID: (("penguinslicer-state", "penguinslicer-log"), False)})
    assert check(clock, fake)[0] == 1


def test_a_credential_r2_does_not_know_fails_and_no_secret_is_said(clock):
    fake = fake_r2(clock, credentials={"another-id": "another-secret"})
    status, said = check(clock, fake)
    assert status == 1 and "InvalidAccessKeyId" in said and FRONT_SECRET not in said


@pytest.mark.parametrize("name", sorted(ENVIRON))
def test_a_setting_missing_stops_it_naming_the_setting(clock, name):
    environ = {k: v for k, v in ENVIRON.items() if k != name}
    status, said = check(clock, fake_r2(clock), environ)
    assert status == 2 and said == f"stopped: {name} is not set\n"


def test_it_is_a_command_of_the_front_servers(monkeypatch):
    from penguin_front.__main__ import main

    seen = []
    monkeypatch.setattr(credentials_check, "main",
                        lambda argv, **kwargs: seen.append(argv) or 0)
    assert main(["check-credentials"], environ={}, stdout=io.StringIO()) == 0
    assert seen == [[]]
