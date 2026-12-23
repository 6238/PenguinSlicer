use std::process::ExitCode;

fn main() -> ExitCode {
    let given: Vec<_> = std::env::args_os().skip(1).collect();
    ExitCode::from(penguinslicer_connector::commands::main(&given))
}
