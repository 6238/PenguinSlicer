"""Printer delivery's relay. See delivery/README.md.

The front server imports only the names contracts/relay-caller.md lists: `Relay` and the
objects and exceptions of its calls, `FolderStore` and `testing.store_tests`. The rest
(`create_app` with its `Group` and `CallerFile`, the relay as its own Flask application) is
printer delivery's own, kept for the stand-in caller of "Try it on one machine" and the
tests of the code as built.
"""

from .app import create_app, relay_of
from .caller import CallerFile, Group
from .contract import (Answer, Asker, ConditionFailed, NotFound, RelaySettings, SecretKeys,
                       SlicedFile, SlicedFileGone, SliceUse, StoreUnavailable,
                       UnknownDelivery)
from .errors import error_report
from .relay import PrinterRelay
from .service import Relay, Subscription
from .store import FolderStore

__all__ = [
    'Relay', 'RelaySettings', 'SecretKeys', 'Asker', 'SlicedFile', 'Answer', 'Subscription',
    'SliceUse', 'UnknownDelivery', 'StoreUnavailable', 'NotFound', 'ConditionFailed',
    'SlicedFileGone', 'FolderStore',
    'create_app', 'relay_of', 'error_report', 'CallerFile', 'Group', 'PrinterRelay',
]
