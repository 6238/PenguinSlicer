# Limits and figures

| Limit | Figure | Why |
|---|---|---|
| Instances printed together | 150 <!-- figure: max_instances --> | A larger plate slices too slowly. |
| Different parts | 25 <!-- figure: max_parts --> | Each part is sent on its own. |
| A part's size | 7.5 MB <!-- figure: part_bytes --> | Larger files are too detailed. |
| A sliced file's size | 50 MB <!-- figure: sliced_file_bytes --> | The printer's storage is small. |
| How long a sliced file is kept | 2 hours <!-- figure: sliced_file_kept_h --> | Storage costs money. |
| Filaments in a configuration | 20 <!-- figure: filaments_max --> | Lists stay short. |
| Profiles per filament | 20 <!-- figure: profiles_max --> | Lists stay short. |
| A name's length | 40 characters <!-- figure: name_chars --> | Names fit the panel. |
| Nozzles on a printer | 8 <!-- figure: nozzles_max --> | No printer has more. |
| Printers served by one computer | 10 <!-- figure: printers_per_connector --> | One computer serves them. |
| Computers serving printers | 20 <!-- figure: connectors_max --> | A bound on records. |
| Saves the History keeps | 100 <!-- figure: history_kept --> | Older saves go. |
| How long an ending stays news | 12 hours <!-- figure: news_window_h --> | It stops being news. |
| How long a part waits in the browser | 12 hours <!-- figure: part_wait_h --> | The browser's storage is small. |
| A part's upload | 60 seconds <!-- figure: upload_s --> | A stuck upload ends. |
| A slice's time | 240 seconds <!-- figure: slice_s --> | The slicer is shared. |
| Slices running at once | 1 <!-- figure: slices_running --> | Memory decides. |
| Slices waiting | 4 <!-- figure: slices_waiting --> | The queue stays short. |
| A quiet print followed | 24 hours <!-- figure: quiet_print_h --> | Following ends. |
| A sign-in unused | 30 days <!-- figure: sign_in_days --> | A sign-in ends. |
