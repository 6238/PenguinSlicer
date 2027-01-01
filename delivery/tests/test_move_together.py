"""A printer connector moved to another configuration while it runs, with both halves together
(contracts/connector-relay.md, "A token of a printer connector that was moved"): what the relay's
own test (relay/tests/test_relay_move_connector.py) cannot show, that the connector, which knows
nothing of a move, takes up the token it is handed, goes on with the printer it has and prints
what is sent there, and starts from the same settings file afterwards."""

import joined_steps
from harness import ProcessShop
from link_faults import CONTENT, SLICED_NAME
from service_fakes import sliced_file


def test_a_move_needs_nothing_at_the_computer(tmp_path):
    with ProcessShop(tmp_path) as shop:
        shop.online()
        token = joined_steps.moved_and_prints(
            shop, sliced_file(name=SLICED_NAME, data=CONTENT), CONTENT)
        shop.restart_connector()
        made = len(shop.link.delivered)
        assert shop.drive(60, lambda: shop.synced_since(made))
        assert shop.config.token == token
        assert [p.printer for p in shop.config.printers] == [shop.printer_id]
