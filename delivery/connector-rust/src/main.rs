use std::panic::{AssertUnwindSafe, catch_unwind};
use std::process::ExitCode;

use penguinslicer_connector::{commands, interrupt, screen, system};

fn main() -> ExitCode {
    let given: Vec<_> = std::env::args_os().skip(1).collect();
    system::note_panics();
    let ended = catch_unwind(AssertUnwindSafe(|| commands::main(&given)));
    let status = ended.unwrap_or_else(|panic| {
        let fault = system::fault_of(&*panic);
        let place = fault.place.map(|place| format!(" ({place})")).unwrap_or_default();
        screen::say(&format!(
            "error: the printer connector stopped, because of a fault in it: {}{place}",
            screen::cleaned(&fault.message)
        ));
        commands::FAILED
    });
    if status != 0 && !interrupt::asked() {
        screen::keep_window();
    }
    ExitCode::from(status)
}
