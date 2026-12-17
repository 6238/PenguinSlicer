"""The printer, played by a stand-in with PrinterLink's methods.

It keeps the bytes it was sent, and once started it reports `running` under the name it
was uploaded as, without the extension, the way the H2S reports `subtask_name` (the
connector's `job_name`). It is not the simulated printer (`delivery/simulator/`), which plays
the printer's own protocols over sockets; this one sits at the PrinterLink seam.
"""

import threading

#: The model as the connector reports an H2S that answered the model question "Bambu Lab H2S".
IDENTITY = {'model': 'H2S', 'name': 'Stand-in printer', 'serial': 'STANDIN0001'}


def _stem(remote_name):
    return remote_name[:-len('.gcode.3mf')] if remote_name.endswith('.gcode.3mf') else remote_name


class StandInPrinter:
    @property
    def model(self):
        """The model as PrinterLink gives it once the printer answered the model question
        (the connector reports it in each sync body's `model`, which the relay's send reads);
        None for a printer that did not answer."""
        return IDENTITY['model']

    def __init__(self, on_change=None):
        self._lock = threading.Lock()
        self._on_change = on_change
        self.received = {}                  # remote name -> bytes, while on the printer
        self.uploads = []                   # (remote name, bytes) of every upload, kept
        self.started = []
        self.started_from = []              # the source each start named, None for none
        self.deleted = []
        #: The stop messages it was sent, and whether it obeys the next.
        self.stops = 0
        self.stop_obeyed = True
        self._snapshot = self._idle()

    @staticmethod
    def _idle():
        return {'state': 'idle', 'file': '', 'job_name': '', 'percent': None,
                'remaining_min': None, 'layer': 0, 'layers': 0, 'error': None,
                'stage_code': 255, 'stage': 'idle', 'stage_label': 'Idle',
                'printer': dict(IDENTITY)}

    def _change(self, text):
        if self._on_change:
            self._on_change(text)

    def connect(self):
        return self

    def disconnect(self):
        pass

    def snapshot(self):
        with self._lock:
            return dict(self._snapshot, printer=dict(self._snapshot['printer']))

    def upload(self, local_path, remote_name, *, progress=None, cancelled=None):
        with open(local_path, 'rb') as fh:
            data = fh.read()
        with self._lock:
            self.received[remote_name] = data
            self.uploads.append((remote_name, data))
        if progress is not None:
            progress(len(data), len(data))
        self._change(f'received {remote_name} ({len(data)} bytes)')
        return f'the printer has all {len(data)} bytes'

    def delete(self, remote_name):
        """PrinterLink.delete's answer: (outcome, the printer's answer), the outcomes spelled
        as penguin_delivery_connector.printer's REMOVED and NOT_ON_PRINTER."""
        with self._lock:
            existed = self.received.pop(remote_name, None) is not None
            self.deleted.append(remote_name)
        if existed:
            return 'removed', '250 Deleted.'
        return 'not_on_printer', '550 No such file.'

    def start(self, remote_name, source=None):
        """PrinterLink.start: `source` is the job's `print_from`, left out for none."""
        with self._lock:
            if remote_name not in self.received:
                return False
            self.started.append(remote_name)
            self.started_from.append(source)
            self._snapshot = dict(self._idle(), state='running', file=_stem(remote_name),
                                  job_name=_stem(remote_name), percent=0, remaining_min=1,
                                  layers=1, stage_code=0, stage='printing',
                                  stage_label='Printing')
        self._change(f'printing {remote_name}')
        return True

    def stop(self):
        """PrinterLink.stop: the stop message published. A print going or paused ends as the
        H2S is believed to end a stopped print: failed, with a cancelling code
        (0x0300400C). `stop_obeyed` False plays a printer that ignores it."""
        with self._lock:
            self.stops += 1
            obeyed = self.stop_obeyed
            if obeyed and self._snapshot['state'] in ('running', 'paused'):
                self._snapshot = dict(self._snapshot, state='error',
                                      error='PRINT_ERROR_0300400C')
            else:
                obeyed = False
        if obeyed:
            self._change('stopped')
        return True

    def finish(self):
        """The print ends: the H2S reports FINISH under the same name."""
        with self._lock:
            self._snapshot = dict(self._snapshot, state='finished', percent=100,
                                  remaining_min=0)
        self._change('finished')
