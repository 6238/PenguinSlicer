"""Files removed from the printer, the nozzle and the filament source across the two halves
(T12.3, T13.6, T14.6): the real connector's run loop and the real relay on the shop's fake
clock, the connector hearing the stand-in printer through the real PrinterLink, its report
carrying the nozzle and the AMS in the forms the H2S is believed to send (believed, not seen:
the log held no printer message when this was built).

Each half's own rules are tested in its suite (relay/tests/test_relay_remove_files.py,
test_relay_plate_fit.py, test_relay_filament_sources.py; connector/tests/
test_connector_remove_files.py, test_connector_filament_source.py). These hold what neither
half shows alone: that the name the connector wrote travels back to it through the relay and
the file is removed only after its print; that the nozzle the connector passes on in the
printer's report is the one the relay refuses a plate for; that the source the page names
reaches the printer's start command; that a slot emptied before the start ends the job with
nothing started; and that a printer drawing from another source is written to the log."""

from penguin_delivery_relay import PlateNeeds

from link_faults import Shop

#: The AMS of one unit, believed form (Orca's source): slot 0 PLA, slot 1 PETG, slot 2 no
#: spool; the external spool loaded, holding PLA.
AMS = {'tray_now': '254', 'tray_exist_bits': '3',
       'ams': [{'id': '0', 'info': '1001', 'tray': [
           {'id': '0', 'tray_type': 'PLA', 'tray_color': 'FF0000FF', 'tag_uid': '0102030405060708'},
           {'id': '1', 'tray_type': 'PETG', 'tray_color': '00FF00FF'},
           {'id': '2'}]}]}
EXTERNAL = {'id': '254', 'tray_type': 'PLA', 'tray_color': '000000FF'}
SLOT_1 = {'kind': 'ams', 'unit': 0, 'slot': 1}


def shop_with_ams(tmp_path, **extra):
    shop = Shop(tmp_path, linked=True)
    shop.printer.report_extra = {'nozzle_diameter': '0.4', 'nozzle_type': 'HH01',
                                 'ams': dict(AMS), 'vt_tray': dict(EXTERNAL), **extra}
    shop.online()
    return shop


def relay_lines(shop, event):
    return [fields for component, event_, fields in shop.bench.log
            if component == 'relay' and event_ == event]


def test_a_finished_prints_file_is_removed_from_the_printer_and_never_while_it_prints(tmp_path):
    shop = Shop(tmp_path)
    shop.printer.print_seconds = 600
    shop.online()
    job_id = shop.send()
    assert shop.drive(300, lambda: (shop.report(job_id) or {}).get('stage') == 'printing')
    shop.drive(120)                                    # printing: named to nobody yet
    assert shop.printer.deleted == []
    assert shop.drive(900, lambda: shop.final(job_id))
    assert shop.drive(60, lambda: shop.printer.deleted)
    [name] = shop.printer.deleted
    assert name == shop.printer.started[0] and shop.printer.received == {}
    assert shop.drive(60, lambda: relay_lines(shop, 'printer_file_removed'))
    shop.drive(60)
    assert shop.printer.deleted == [name]              # removed once, then named no more


def test_the_nozzle_the_connector_passes_on_is_the_one_the_relay_refuses_a_plate_for(tmp_path):
    shop = shop_with_ams(tmp_path, nozzle_diameter='0.6', nozzle_type='HS01')
    assert shop.drive(30, lambda: shop.status()['nozzle'] is not None)
    assert shop.status()['nozzle'] == {'diameter_mm': 0.6, 'flow': 'standard'}
    answer = shop.send_answer(needs=PlateNeeds('PLA', 0.6, 'high_flow'))
    assert (answer.status, answer.body['code']) == (409, 'delivery.nozzle_mismatch')
    assert shop.printer.uploads == []


def test_a_print_sent_from_a_slot_is_started_from_that_slot(tmp_path):
    shop = shop_with_ams(tmp_path)
    assert shop.drive(30, lambda: shop.status()['filament_sources'])
    job_id = shop.send(print_from=SLOT_1, needs=PlateNeeds('PETG', 0.4, 'high_flow'))
    assert shop.drive(300, lambda: (shop.report(job_id) or {}).get('stage') == 'printing')
    assert shop.printer.started_from == [SLOT_1]
    assert shop.printer.report_extra['ams']['tray_now'] == '1'
    shop.drive(60)
    assert relay_lines(shop, 'filament_source_not_used') == []


def test_a_print_sent_naming_no_source_is_started_from_the_external_spool(tmp_path):
    shop = shop_with_ams(tmp_path)
    job_id = shop.send()
    assert shop.drive(300, lambda: (shop.report(job_id) or {}).get('stage') == 'printing')
    assert shop.printer.started_from == [None]


def test_a_slot_emptied_before_the_start_ends_the_job_with_nothing_started(tmp_path):
    shop = shop_with_ams(tmp_path)
    assert shop.drive(30, lambda: shop.status()['filament_sources'])
    job_id = shop.send(print_from=SLOT_1)

    def empty_slot_1():
        units = [dict(u, tray=[t if t['id'] != '1' else {'id': '1'} for t in u['tray']])
                 for u in shop.printer.report_extra['ams']['ams']]
        shop.printer.report_extra['ams'] = dict(shop.printer.report_extra['ams'], ams=units)

    empty_slot_1()                       # taken out after the send was accepted
    assert shop.drive(300, lambda: shop.final(job_id))
    report = shop.report(job_id)
    assert (report['state'], (report.get('error') or {}).get('code')) == (
        'failed', 'delivery.filament_source_empty_at_start')
    assert shop.printer.started == [] and shop.printer.received == {}


def test_a_printer_that_draws_from_another_source_is_written_to_the_log_once(tmp_path):
    shop = shop_with_ams(tmp_path)
    shop.printer.ignores_slot = True
    shop.printer.print_seconds = 3600
    assert shop.drive(30, lambda: shop.status()['filament_sources'])
    job_id = shop.send(print_from=SLOT_1)
    assert shop.drive(300, lambda: relay_lines(shop, 'filament_source_not_used'))
    shop.drive(120)
    [line] = relay_lines(shop, 'filament_source_not_used')
    assert line['delivery'] == job_id
    assert shop.report(job_id)['state'] == 'running'   # the print goes on
