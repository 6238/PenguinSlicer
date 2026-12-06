"""The check of the owner's R2 credentials (`python -m penguin_front check-credentials`, run
by `python -m penguin_deploy setup` before anything is given to Railway; README-details.md,
"Trying the owner's credentials"): the front server's pair writes and deletes one small file
under the reserved prefix in each of its two buckets; the read-only pair lists the log bucket
and is shown NOT to be able to write there. Against the fake of R2, with each credential
limited as the owner's steps make them."""

import io

import pytest

from penguin_front import credentials_check
from r2_fake import FakeR2

FRONT_ID, FRONT_SECRET = "front-key-id", "front-secret-made-up"
READER_ID, READER_SECRET = "reader-key-id", "reader-secret-made-up"
ENDPOINT = "https://account.r2.example"
ENVIRON = {"PENGUIN_R2_ENDPOINT": ENDPOINT, "PENGUIN_R2_ACCESS_KEY_ID": FRONT_ID,
           "PENGUIN_R2_SECRET_ACCESS_KEY": FRONT_SECRET,
           "PENGUIN_STATE_BUCKET": "penguinslicer-state",
           "PENGUIN_LOG_BUCKET": "penguinslicer-log",
           "PENGUIN_LOG_READER_ENDPOINT": ENDPOINT,
           "PENGUIN_LOG_READER_BUCKET": "penguinslicer-log",
           "PENGUIN_LOG_READER_ACCESS_KEY_ID": READER_ID,
           "PENGUIN_LOG_READER_SECRET_ACCESS_KEY": READER_SECRET}
AS_MADE = {FRONT_ID: (("penguinslicer-state", "penguinslicer-log"), True),
           READER_ID: (("penguinslicer-log",), False)}


def fake_r2(clock, scopes=AS_MADE, credentials=None):
    return FakeR2(clock, credentials or {FRONT_ID: FRONT_SECRET, READER_ID: READER_SECRET},
                  buckets=("penguinslicer-state", "penguinslicer-log"), scopes=scopes)


def check(clock, fake, environ=ENVIRON):
    out = io.StringIO()
    status = credentials_check.main([], environ=environ, stdout=out, stderr=io.StringIO(),
                                    clock=clock, transport=fake.transport())
    return status, out.getvalue()


def test_credentials_as_the_owners_steps_make_them_pass_and_leave_nothing(clock):
    fake = fake_r2(clock)
    status, said = check(clock, fake)
    assert status == 0, said
    assert said.splitlines() == [
        "ok: the front server's credential wrote and deleted a file in penguinslicer-state",
        "ok: the front server's credential wrote and deleted a file in penguinslicer-log",
        "ok: the read-only credential listed penguinslicer-log",
        "ok: the read-only credential could not write in penguinslicer-log",
        "the owner's R2 credentials passed their check"]
    assert fake.keys("penguinslicer-state") == [] and fake.keys("penguinslicer-log") == []
    written = [path for method, path, *_ in fake.requests if method == "PUT"]
    assert written and all(f"/{credentials_check.PREFIX}" in path for path in written)


def test_a_front_credential_limited_to_one_bucket_fails_naming_the_other(clock):
    fake = fake_r2(clock, dict(AS_MADE, **{FRONT_ID: (("penguinslicer-state",), True)}))
    status, said = check(clock, fake)
    assert status == 1
    assert "FAILED: the front server's credential could not write in penguinslicer-log " \
           "(writing credential-check/" in said and "R2 answered 403 AccessDenied" in said
    assert said.splitlines()[-1].startswith("the owner's R2 credentials did NOT pass")


def test_a_read_only_credential_that_can_write_fails_and_its_file_is_removed(clock):
    fake = fake_r2(clock, dict(AS_MADE, **{READER_ID: (("penguinslicer-log",), True)}))
    status, said = check(clock, fake)
    assert status == 1
    assert "FAILED: the read-only credential COULD write in penguinslicer-log" in said
    assert fake.keys("penguinslicer-log") == []


def test_a_file_the_read_only_credential_wrote_and_nothing_can_delete_is_named(clock):
    fake = fake_r2(clock, {FRONT_ID: (("penguinslicer-state",), True),
                           READER_ID: (("penguinslicer-log",), True)})
    status, said = check(clock, fake)
    assert status == 1
    [left] = fake.keys("penguinslicer-log")
    assert f"the file {left} it wrote is left in penguinslicer-log" in said


def test_a_read_only_credential_that_cannot_list_fails(clock):
    fake = fake_r2(clock, dict(AS_MADE, **{READER_ID: (("penguinslicer-state",), False)}))
    status, said = check(clock, fake)
    assert status == 1 and "FAILED: the read-only credential could not list " \
                           "penguinslicer-log" in said


def test_a_credential_r2_does_not_know_fails_and_no_secret_is_said(clock):
    fake = fake_r2(clock, credentials={READER_ID: READER_SECRET})
    status, said = check(clock, fake)
    assert status == 1 and "InvalidAccessKeyId" in said
    for secret in (FRONT_SECRET, READER_SECRET):
        assert secret not in said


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
