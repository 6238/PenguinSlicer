"""The calibration's series of pictures (docs/specs/2026-12-22-printer-camera-design.md, "The
calibration run"), sent behind camera_reader.py to a printer connector in debug mode:

    make -C deploy camera-calibration OUT=<folder outside the checkout>

One picture with the light as it is, several in a row, one with the lights off and one with
them on again (left out while the printer prints), and how often a complete picture comes. It
prints one JSON line a step and leaves each picture as an .h264 file. The printer connector
puts the lights back."""

import json

IN_A_ROW = 5
MEASURE_S = 12.0
LIGHT_WAIT_S = 15.0
PORT_USED = printer.camera_ports[0]  # noqa: F821 - given by the debug mode, as `printer` is


def say(step, **figures):
    print(json.dumps({'step': step, **figures}), flush=True)


def picture(step, measure=False):
    figures, camera = {}, None
    try:
        camera = Camera(printer, PORT_USED, PATH, figures)  # noqa: F821
        camera.open()
        for _when, _size, units in camera.pictures():
            taken = camera.complete(units)
            if taken:
                sps, pps, slices = taken
                camera._note('picture_after_s')
                figures['picture_size'] = '{} x {}'.format(*picture_size(sps))  # noqa: F821
                data = b''.join(b'\0\0\0\1' + unit for unit in (sps, pps, *slices))
                figures['picture_bytes'] = len(data)
                with open(step.replace(' ', '-') + '.h264', 'wb') as fh:
                    fh.write(data)
                break
        if measure:
            began, count, total, complete = time.monotonic(), 0, 0, []  # noqa: F821
            try:
                for when, size, units in camera.pictures(MEASURE_S):
                    count, total = count + 1, total + size
                    if camera.complete(units):
                        complete.append(round(when - began, 2))
            except Failed as failure:  # noqa: F821
                figures['measuring_ended'] = str(failure)
            lasted = time.monotonic() - began  # noqa: F821
            figures.update(pictures_a_second=round(count / lasted, 1),
                           megabits_a_second=round(total * 8 / lasted / 1e6, 2),
                           complete_pictures_at_s=complete)
        camera.end()
    except Exception as failure:            # recorded, and the series goes on
        figures['failed'] = f'{type(failure).__name__}: {failure}'
    say(step, **figures)


def lights(mode):
    """Switch every chamber light reported to `mode`; when the report says so is a figure."""
    began, nodes = time.monotonic(), sorted(lights_now())  # noqa: F821
    answers = {}
    for node in nodes:
        try:
            answers[node] = printer.light(node, mode)  # noqa: F821
        except Exception as refused:
            answers[node] = str(refused)
    while time.monotonic() - began < LIGHT_WAIT_S:  # noqa: F821
        if all(lights_now().get(node) == mode for node in nodes):
            break
        time.sleep(0.2)  # noqa: F821
    say('lights ' + mode, answers=answers, reported=lights_now(),
        after_s=round(time.monotonic() - began, 2))  # noqa: F821


def lights_now():
    return {light['node']: light.get('mode')
            for light in printer.state().get('lights_report') or []  # noqa: F821
            if str(light.get('node', '')).startswith('chamber_light')}


state = printer.state()  # noqa: F821
printing = state.get('gcode_state') not in ('IDLE', 'FINISH', 'FAILED', None)
say('state', **{**state, 'ipcam': {key: value for key, value in (state.get('ipcam') or {}).items()
                                   if key != 'rtsp_url'},
                'liveview': 'off' if (state.get('ipcam') or {}).get('rtsp_url') == 'disable'
                else 'on' if (state.get('ipcam') or {}).get('rtsp_url') else 'not said',
                'printing': printing})
picture('during a print' if printing else 'as it is', measure=True)
for number in range(1, IN_A_ROW + 1):
    picture(f'in a row {number}')
if not printing:
    lights('off')
    picture('light off')
    lights('on')
    picture('light on again')
