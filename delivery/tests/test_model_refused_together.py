"""A send to a printer of no model PenguinSlicer sends to is refused, through a
connector's process and the relay together (docs/specs/2026-12-15-other-bambu-models-design-details.md,
"The printer object": with `not_in_catalog` or `model_not_known` "a send ... is refused").

What this shows that `relay/tests/test_model_families.py` cannot: the model the
connector reports reaches the relay's record, and the relay's send, not only
`model_families.send_refusal`, refuses on it, with nothing sent to the printer. The rest of
this folder's tests drive a printer that reports the H2S."""

import pytest

from together import stand_in

from harness import ProcessShop


@pytest.mark.parametrize('model, standing, message', [
    (None, 'model_not_known',
     'Shop H2S has not told PenguinSlicer which Bambu Lab model it is.'),
    # The connector reports the short form; the relay writes the record's model in the one
    # form, "Bambu Lab " added, which the sentence names for a model no table lists.
    ('Stand-in', 'not_in_catalog',
     'PenguinSlicer does not slice for a Bambu Lab Stand-in yet.')])
def test_a_send_to_a_printer_of_no_model_sent_to_is_refused(tmp_path, monkeypatch, model,
                                                           standing, message):
    monkeypatch.setitem(stand_in.IDENTITY, 'model', model)
    shop = ProcessShop(tmp_path)
    shop.online()
    assert shop.listed()['model_standing'] == standing
    answer = shop.send_answer()
    assert (answer.status, answer.body['code']) == (409, 'delivery.model_cannot_be_sent_to')
    assert answer.body['message'] == message
    shop.drive(60)
    assert shop.printer.uploads == [] and shop.printer.started == []
