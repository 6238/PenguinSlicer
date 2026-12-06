"""Every refusal of `POST /api/onshape/parts`, each produced on purpose and equal to its
example but for the `detail` (contracts/onshape-front-server.md, "The refusals";
contracts/examples/onshape-front/pick-*.json)."""

import pytest

from front_helpers import Lines, front, sign_in
from panel_helpers import CountingStream, example, panel_headers, pick_body, post_pick
from penguin_front.errors import SERVICE_MESSAGE, SERVICE_REMEDY
from penguin_front.picks import PICK_BOUND_S, PICKS_PER_MINUTE
from pick_fixtures import *  # noqa: F403 - the fixtures


def assert_example(answer, name, status):
    report = answer.get_json()
    assert answer.status_code == status, report
    expected = example(f"pick-{name}.json")
    assert {k: v for k, v in report.items() if k != "detail"} == \
        {k: v for k, v in expected.items() if k != "detail"}
    return report


def with_pick(**pick):
    body = pick_body()
    body["pick"] = pick
    return body


def test_onshape_refusing_the_export_is_export_failed(client, onshape):
    onshape.plan("export", 400, {"message": "Bad Request"})
    report = assert_example(post_pick(client), "export-failed", 502)
    assert report["detail"] == example("pick-export-failed.json")["detail"]


def test_a_surface_is_not_a_solid(client):
    body = pick_body()
    body["pick"]["partId"] = "JHF"
    assert_example(post_pick(client, body), "not-a-solid", 422)


def test_an_instance_of_standard_content_is_refused(client):
    body = pick_body("pick-request-assembly.json")
    body["pick"]["occurrencePath"] = ["MScrewInstance00000004"]
    assert_example(post_pick(client, body), "standard-content", 422)


def test_a_path_the_definition_does_not_follow_to_a_part_says_where_the_walk_stopped(
        client, log):
    # clicking again cannot help (SEEN Sun 2026-12-06: the same pick refused five times), so
    # its own code and sentences; the line says where the walk stopped, holding no id
    body = pick_body("pick-request-assembly.json")
    body["pick"]["occurrencePath"] = ["MSubAssembly1Instance00", "INoSuchInstance0001"]
    report = assert_example(post_pick(client, body), "path-not-followed", 422)
    assert report["detail"] == example("pick-path-not-followed.json")["detail"]
    walk = log.events("pick")[0]["walk"]
    assert walk["matched"] == 1 and walk["types"] == ["Assembly"]
    assert walk["unmatched_letter"] == "I" and walk["unmatched_in_occurrences"] is False
    assert "INoSuchInstance0001" not in str(walk)


def test_a_pick_with_no_part_id_is_unreadable_and_says_it_is_a_fault(client, onshape):
    answer = post_pick(client, with_pick(elementId="5f0c2a9e1b7d4c3a8e6f0003",
                                         entityType="BODY", selectionType="ENTITY"))
    report = assert_example(answer, "unreadable", 422)
    assert report["detail"] == example("pick-unreadable.json")["detail"]
    assert onshape.requests == []


@pytest.mark.parametrize("change", [
    {"elements": [{"id": "5f0c2a9e1b7d4c3a8e6f0003", "elementType": "DRAWING"}]},
    {"elements": []}, {"parts": {"not": "a list"}}, {"definition": []},
])
def test_an_element_or_answer_the_reader_cannot_use_is_unreadable(client, onshape, change):
    for name, value in change.items():
        setattr(onshape, name, value)
    body = pick_body("pick-request-assembly.json") if "definition" in change else None
    assert_example(post_pick(client, body), "unreadable", 422)


def test_a_list_of_elements_that_is_no_list_is_unreadable(client, onshape):
    onshape.plan("kind", 200, {"items": []})
    assert_example(post_pick(client), "unreadable", 422)


def assembly(path):
    body = pick_body("pick-request-assembly.json")
    body["pick"]["occurrencePath"] = path
    return body


def test_a_part_the_definition_says_is_no_solid_is_not_a_solid(client, onshape):
    onshape.definition = {**onshape.definition, "parts": [
        {**part, "bodyType": "sheet"} for part in onshape.definition["parts"]]}
    report = post_pick(client, assembly(["MRibInstance000000001"])).get_json()
    assert report["code"] == "onshape.not_a_solid"
    assert report["message"] == "Shooter Hood Rib is not a solid part, so it was not added."


def test_an_instance_naming_a_document_of_another_form_is_unreadable(client, onshape):
    root = onshape.definition["rootAssembly"]
    onshape.definition = {**onshape.definition, "rootAssembly": {**root, "instances": [
        {**root["instances"][0], "documentId": "../../x"}] + root["instances"][1:]}}
    report = post_pick(client, assembly(["MRibInstance000000001"])).get_json()
    assert report["code"] == "onshape.pick_unreadable" and "another form" in report["detail"]


def test_an_unexpected_failure_still_writes_the_picks_line(client, log, monkeypatch):
    from penguin_front import pick_reading

    def broken(_pick):
        raise RuntimeError("a fault planted by the test")

    monkeypatch.setattr(pick_reading, "read_pick", broken)
    answer = post_pick(client)
    assert (answer.status_code, answer.get_json()["code"]) == (500, "front.unexpected")
    assert log.events("pick")[0]["outcome"] == "front.unexpected"


def test_a_second_unauthorised_call_in_one_pick_is_not_signed_in(client, onshape, log):
    onshape.plan("kind", 401, {"message": "Unauthorized"})
    onshape.plan("export", 401, {"message": "Unauthorized"})
    answer = post_pick(client)
    assert (answer.status_code, answer.get_json()["code"]) == (401, "front.not_signed_in")
    assert [line["outcome"] for line in log.events("onshape_renewal")] == ["renewed"]


def test_a_context_without_server_is_usable(client):
    body = pick_body()
    del body["context"]["server"]
    assert post_pick(client, body).status_code == 200


def test_an_answer_that_is_not_json_is_unreadable(client, onshape):
    onshape.plan("parts", 200, b"<html>")
    assert_example(post_pick(client), "unreadable", 422)


def test_an_assembly_pick_with_no_path_is_unreadable(client):
    body = pick_body("pick-request-assembly.json")
    del body["pick"]["occurrencePath"]
    assert "occurrence path" in assert_example(post_pick(client, body), "unreadable",
                                               422)["detail"]


def test_a_part_over_7_5_mb_is_too_detailed(client, onshape):
    onshape.stl = b"\0" * 7_900_000
    assert_example(post_pick(client), "part-too-detailed", 413)


def test_onshape_failing_a_call_is_unreachable_named_when_the_name_is_known(client, onshape):
    onshape.plan("export", 503, {"message": "down"})
    report = assert_example(post_pick(client), "unreachable", 503)
    assert report["retryable"] is True


def test_onshape_not_answering_before_a_name_is_known_is_unreachable_unnamed(client, onshape):
    onshape.stop()
    report = post_pick(client).get_json()
    assert report["code"] == "onshape.unreachable"
    assert report["message"] == ("Onshape did not answer while PenguinSlicer looked up the "
                                 "part you clicked.")
    assert "where" not in report


@pytest.mark.parametrize("given, sent", [("12", "12"), ("1", "1"), ("300", "300"),
                                         ("301", "5"), ("0", "5"), ("soon", "5"), (None, "5")])
def test_onshape_asking_to_wait_is_asked_too_often_with_its_wait(client, onshape, given, sent):
    onshape.plan("parts", 429, {"message": "Too many"},
                 headers={} if given is None else {"Retry-After": given})
    answer = post_pick(client)
    assert_example(answer, "asked-too-often", 429)
    assert answer.headers["Retry-After"] == sent


def test_calls_passing_60_seconds_together_took_too_long(client, onshape, clock):
    onshape.on_call["export"] = lambda: clock.advance(PICK_BOUND_S + 1)
    report = assert_example(post_pick(client), "took-too-long", 504)
    assert "passed 60 s together" in report["detail"]


def test_the_bound_holds_for_the_last_hop_too(client, onshape, clock):
    onshape.on_call["download"] = lambda: clock.advance(PICK_BOUND_S + 1)
    report = assert_example(post_pick(client), "took-too-long", 504)
    assert "in the download call" in report["detail"]


def time_out_at(app, monkeypatch, step):
    """The client's call of `step` times out at once, as httpx's time-out would."""
    from penguin_front.onshape import OnshapeUnreachable

    client = app.extensions["penguin_front"]["onshape"]
    real = client.ask

    def ask(target, tokens, *, step, **kwargs):
        if step == timed:
            raise OnshapeUnreachable(target, "no answer from Onshape: ReadTimeout",
                                     timed_out=True)
        return real(target, tokens, step=step, **kwargs)

    timed = step
    monkeypatch.setattr(client, "ask", ask)


def test_one_call_timing_out_within_its_own_share_is_unreachable(app, client, monkeypatch):
    time_out_at(app, monkeypatch, "export")
    assert_example(post_pick(client), "unreachable", 503)


def test_a_call_cut_by_what_is_left_of_the_60_seconds_took_too_long(app, client, onshape,
                                                                   clock, monkeypatch):
    onshape.on_call["units"] = lambda: clock.advance(PICK_BOUND_S - 5)
    time_out_at(app, monkeypatch, "export")
    assert_example(post_pick(client), "took-too-long", 504)


def test_a_pick_that_runs_out_of_time_before_a_name_is_unnamed(client, onshape, clock, log):
    onshape.on_call["kind"] = lambda: clock.advance(PICK_BOUND_S)
    report = post_pick(client).get_json()
    assert report["code"] == "onshape.took_too_long"
    assert report["message"] == ("Onshape took too long to answer about the part you "
                                 "clicked, so it was not added.")
    assert [r["step"] for r in onshape.requests] == ["kind"]


@pytest.mark.parametrize("step, status", [("kind", 403), ("kind", 404), ("parts", 404),
                                          ("export", 403)])
def test_onshape_refusing_the_document_is_document_not_readable(client, onshape, step,
                                                                status):
    onshape.plan(step, status, {"message": "no"})
    assert_example(post_pick(client), "document-not-readable", 403)


def test_a_404_of_the_export_is_export_failed(client, onshape):
    onshape.plan("export", 404, {"message": "no"})
    assert post_pick(client).get_json()["code"] == "onshape.export_failed"


def test_a_spent_allowance_is_the_services_words_with_the_cause_in_the_detail(client,
                                                                             onshape):
    onshape.plan("kind", 402, {"message": "Payment required"})
    report = assert_example(post_pick(client), "allowance-spent", 503)
    assert (report["message"], report["remedy"]) == (SERVICE_MESSAGE, SERVICE_REMEDY)
    assert report["detail"].startswith("Onshape answered 402: the year's allowance of calls "
                                       "is spent.\npick 1: ")


def test_a_user_may_send_30_picks_a_minute(client, onshape, clock, log):
    unreadable = with_pick(entityType="BODY")
    for _ in range(PICKS_PER_MINUTE):
        assert post_pick(client, unreadable).status_code == 422
    answer = post_pick(client, unreadable)
    assert answer.status_code == 429
    assert answer.get_json()["code"] == "front.too_many_requests"
    assert answer.headers["Retry-After"] == "60"
    assert log.events("pick")[-1]["outcome"] == "front.too_many_requests"
    clock.advance(60)
    assert post_pick(client, unreadable).status_code == 422


def test_the_development_identity_has_no_tokens_and_calls_nothing(tmp_path, clock, onshape):
    client = front(tmp_path, clock, Lines(), **onshape.settings()).test_client()
    sign_in(client)
    answer = post_pick(client, group="dev-group")
    report = answer.get_json()
    assert (answer.status_code, report["code"]) == (502, "onshape.export_failed")
    assert "the development identity holds no tokens" in report["detail"]
    assert onshape.calls == []


def test_a_renewal_refused_on_a_pick_is_sign_in_renewing(client, onshape, clock):
    onshape.refuse_renewals = True
    clock.advance(3600)
    assert post_pick(client).get_json()["code"] == "front.sign_in_renewing"


def test_a_renewal_unanswered_on_a_pick_is_onshape_unreachable(client, onshape, clock):
    onshape.stop()
    clock.advance(3600)
    assert post_pick(client).get_json()["code"] == "onshape.unreachable"


def test_a_pick_needs_the_sign_in_and_a_group_the_cookie_lists(app, client):
    assert post_pick(app.test_client()).get_json()["code"] == "front.not_signed_in"
    assert post_pick(client, group="61a9c0d2e4b7f80012345678").get_json()["code"] == \
        "front.group_not_allowed"


def bad(**changes):
    body = pick_body()
    for name, value in changes.items():
        if value is ...:
            del body[name]
        else:
            body[name] = value
    return body


def in_context(**changes):
    body = pick_body()
    for name, value in changes.items():
        if value is ...:
            del body["context"][name]
        else:
            body["context"][name] = value
    return body


@pytest.mark.parametrize("body", [
    [], "text", bad(context=...), bad(pick=...), bad(pick_number=...), bad(context=[]),
    bad(pick=["JHD"]), bad(pick_number=0), bad(pick_number=True), bad(pick_number=1.5),
    bad(message_id=7),
    in_context(document_id="5f0c2a9e1b7d4c3a8e6f000"), in_context(document_id=...),
    in_context(element_id=...), in_context(element_id="../../x"),
    in_context(workspace_or_version="m"), in_context(configuration=""),
    in_context(configuration=3), in_context(configuration_unfilled=False),
    in_context(server="https://evil.example"), in_context(user_id="me"),
    in_context(workspace_or_version=..., workspace_or_version_id=..., workspace_id=...),
])
def test_a_request_of_the_wrong_form_is_front_bad_request(client, onshape, log, body):
    answer = post_pick(client, body)
    assert (answer.status_code, answer.get_json()["code"]) == (400, "front.bad_request")
    assert onshape.requests == [] and log.events("pick") == []


def test_a_body_over_64_kb_is_front_bad_request(client):
    body = pick_body()
    body["pick"]["padding"] = "x" * 65_536
    assert post_pick(client, body).get_json()["code"] == "front.bad_request"


def test_a_body_whose_length_is_over_64_kb_is_refused_before_it_is_read(client):
    stream = CountingStream(b"x" * (65_536 + 10))
    answer = client.post("/api/onshape/parts", input_stream=stream,
                         environ_overrides={"CONTENT_LENGTH": str(40 * 1024 * 1024)},
                         headers=panel_headers())
    assert answer.get_json()["code"] == "front.bad_request"
    assert stream.read_bytes == 0


def test_a_body_that_is_not_json_is_front_bad_request(client):
    answer = client.post("/api/onshape/parts", data=b"{", headers=panel_headers())
    assert answer.get_json()["code"] == "front.bad_request"


def test_fields_not_named_are_dropped_and_a_long_configuration_is_cut(client, onshape, log):
    body = in_context(configuration="c" * 2500, invented="x")
    body["extra"] = 1
    assert post_pick(client, body).status_code == 200
    context = log.events("pick")[0]["context"]
    assert "invented" not in context and len(context["configuration"]) == 2000
