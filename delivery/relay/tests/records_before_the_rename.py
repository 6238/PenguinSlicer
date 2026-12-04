"""Records written before the rename, kept as data on purpose.

The examples as they stood before the rename (`git show
039fdf4:contracts/examples/relay-caller/<file>`): the connector id under its old key, at
the same format 1. The paired-printer record is made to wait for its token: a code hash
kept, no token collected. The standing check of the old name passes over this one file,
since the old key is the point of it.
"""
from penguin_delivery_relay import records as rec

from service_fakes import CODE, GROUP

OLD_CONNECTOR_KEY = 'daemon'

OLD_DELIVERY_RECORD = {
    'format': 1, 'id': 'j5b20e7c4', 'group': GROUP, OLD_CONNECTOR_KEY: 'd3f8a61c09b27e450',
    'slice': '5e2b8c19', 'file': 'Gusset_Plate-20261128-1205.gcode.3mf',
    'size_bytes': 9437184,
    'sha256': '4b9e0c7d21f35a86e0d4c3b2a19f8e7d6c5b4a39281706f5e4d3c2b1a0f9e8d7',
    'sender': {'user_key': '5f0c2a9e1b7d4c3a8e6f1234', 'name': 'Alex Chen'},
    'description': '8 instances of Gusset Plate', 'sent_at': '2026-11-28T18:12:30Z',
    'collected_at': '2026-11-28T18:12:31Z', 'cancel_asked_at': None,
    'start_allowed_at': '2026-11-28T18:12:44Z', 'start_allowed_to': 'shop-pc-4182-1732816300',
    'start_sent_at': '2026-11-28T18:12:45Z', 'download': 'e1c94a07b3d25f68a0c71e93b4d2f586',
    'sequence': 11, 'ended_at': None, 'ended': None, 'final_report': None}

OLD_PAIRED_RECORD_WAITING = {
    'format': 1, 'group': GROUP, OLD_CONNECTOR_KEY: 'd3f8a61c09b27e450',
    'printer_name': 'Shop H2S', 'printer_model': 'H2S',
    'paired_by': {'user_key': '5f0c2a9e1b7d4c3a8e6f1234', 'name': 'Alex Chen'},
    'paired_at': '2026-11-21T16:04:52Z', 'code_hash': rec.code_hash(CODE),
    'token_collected_at': None, 'token_key': None, 'silent_since': None}
