"""The sign-in across a restart of the front server, in a browser. On one machine the front
server may be started with no cookie key, and then makes one at each start, so a restart makes
every cookie unreadable: the open page's next request is answered `front.not_signed_in`, the page
makes the trip, and `/signin` signs the development identity in again at once, so nothing is lost
(front/README-details.md, "The cookie key on one machine"; docs/architecture.md, "The front server
restarts"). The joined suite found the page showing the refusal instead
(docs/orchestration/phase-2/seam-wizard-front.md)."""

import secrets

from joined.plates import CLAMP_PLATE


def test_a_page_following_its_slice_signs_in_again_and_comes_back_to_it_saying_nothing(
        wizard, wizard_front, slice_service):
    """The everyday case on one machine: the front server restarted (the wizard rebuilt, say)
    while a slice runs. The progress stream ends with the old front server; the new one, with a
    new key, answers its asking front.not_signed_in; the page makes the trip and comes back to its
    slicing card, following the same slice job to its result, with no "Back where you were": the
    user sees only a moment's navigation (the wizard's guide, "Signing in")."""
    slice_service.orca_mode("gate")
    w = wizard()
    w.to_preview([CLAMP_PLATE])
    w.card_stage("Slicing the parts into layers")
    job = w.run("return wizard.storage.plate().slice.id;")

    with w.page.expect_navigation():
        wizard_front.stop()
        wizard_front.cookie_key = secrets.token_urlsafe(32)
        wizard_front.restart()
    w.wait_opened()
    w.until("return wizard.store.get().step === 'preview' && wizard.slicing.model().kind === 'card';",
            what="the slicing card after the trip")
    assert w.page.locator("#notices .notice").count() == 0
    slice_service.release_orca()
    details = w.sliced()
    assert details["slice"] == job, "the same slice job, followed to its result"
    assert w.page.locator("#notices .notice").count() == 0
    trips = [(method, path) for method, path, status in w.answers if path.startswith("/signin")]
    assert trips == [("GET", "/signin?return=%2F")] * 2
    assert len([p for m, p, s in w.answers if m == "POST" and p == "/api/slices"]) == 1
    assert w.problems == []
