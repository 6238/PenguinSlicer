"""A send to a printer of no model PenguinSlicer sends to is refused, through the real
connector and the relay together (docs/specs/2026-12-15-other-bambu-models-design-details.md,
"The printer object": with `not_in_catalog` or `model_not_known` "a send ... is refused").

What this shows that `relay/tests/test_model_families.py` cannot: the model the real
connector reports reaches the relay's record, and the relay's send, not only
`model_families.send_refusal`, refuses on it, with nothing sent to the printer. The rest of
this folder's tests drive a printer that reports the H2S."""

import pytest

from together import stand_in

from link_faults import Shop


@pytest.mark.parametrize('model, standing, message', [
    (None, 'model_not_known',
     'Stand-in printer has not told PenguinSlicer which Bambu Lab model it is.'),
    ('Stand-in', 'not_in_catalog', 'PenguinSlicer does not slice for a Stand-in yet.')])
def test_a_send_to_a_printer_of_no_model_sent_to_is_refused(tmp_path, monkeypatch, model,
                                                           standing, message):
    monkeypatch.setitem(stand_in.IDENTITY, 'model', model)
    shop = Shop(tmp_path)
    shop.online()
    assert shop.status()['model_standing'] == standing
    answer = shop.send_answer()
    assert (answer.status, answer.body['code']) == (409, 'delivery.model_cannot_be_sent_to')
    assert answer.body['message'] == message
    shop.drive(60)
    assert shop.printer.uploads == [] and shop.printer.started == []
