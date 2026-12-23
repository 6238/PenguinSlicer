//! The test build: a connector that speaks the wire (src/wire.rs). It is never released.

use std::process::ExitCode;

fn main() -> ExitCode {
    let (lines, out) = (std::io::stdin().lock(), std::io::stdout());
    ExitCode::from(penguinslicer_connector::wire::speak(lines, out, std::io::stderr()))
}
