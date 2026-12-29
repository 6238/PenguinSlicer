"""Printer delivery's relay. See delivery/README.md.

The front server imports only the names contracts/relay-caller.md lists: `Relay` and the
objects and exceptions of its calls (`PlateNeeds` among them), `FolderStore`, `testing.store_tests`, and the
connector's files it hands out (`pack_connector`, `ConnectorFiles`, `ConnectorUnusable`,
with `WHEEL_NAME` and `ADDRESS_PLACEHOLDER`), and the relay's copy of the table of filament
profile names (`FILAMENT_PROFILE_NAMES`), which the log's reader names a plate's profile by,
and the models of Prusa a person can choose (`PRUSA_MODELS`). The rest
(`PrinterRelay`, the relay's working memory, and `error_report`) is printer delivery's own,
for its tests.
"""

from .contract import (Answer, Asker, ConditionFailed, NotFound, PlateNeeds, RelaySettings,
                       SecretKeys, SlicedFile, SlicedFileGone, SliceUse, StoreUnavailable,
                       UnknownDelivery)
from .connector_files import (ADDRESS_PLACEHOLDER, WHEEL_NAME, ConnectorFiles,
                              ConnectorUnusable, pack_connector)
from .errors import error_report
from .kinds import MODELS as PRUSA_MODELS
from .plate_fit import PROFILE_NAMES as FILAMENT_PROFILE_NAMES
from .relay import PrinterRelay
from .service import Relay, Subscription
from .store import FolderStore

__all__ = [
    'Relay', 'RelaySettings', 'SecretKeys', 'Asker', 'SlicedFile', 'PlateNeeds', 'Answer',
    'Subscription',
    'SliceUse', 'UnknownDelivery', 'StoreUnavailable', 'NotFound', 'ConditionFailed',
    'SlicedFileGone', 'FolderStore', 'error_report', 'PrinterRelay', 'pack_connector',
    'ConnectorFiles', 'ConnectorUnusable', 'WHEEL_NAME', 'ADDRESS_PLACEHOLDER',
    'FILAMENT_PROFILE_NAMES',
]
