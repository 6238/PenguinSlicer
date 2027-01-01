//! A program for the update's tests to update to (tests/test_update.py): it says what it is as
//! the connector does, and STAND_IN makes it misbehave. Never released.

use std::process::ExitCode;

use penguinslicer_connector::{commands, interrupt, swap, version};

/// What the connector's own code does and says in a trial.
fn in_its_trial() {
    commands::main(&std::env::args_os().skip(1).collect::<Vec<_>>());
}

fn main() -> ExitCode {
    let stands_in = std::env::var("STAND_IN").unwrap_or_default();
    if std::env::args().nth(1).as_deref() == Some("version") {
        match stands_in.as_str() {
            "says nothing" => {
                let _ = std::io::stdin().lines().next();
                loop {
                    std::thread::park();
                }
            }
            "spoils itself" => {
                // It passes the trial, and what then takes the place is SPOILED_WITH. Windows lets no
                // program that runs be removed, so it goes beside that file.
                let file = std::env::current_exe().unwrap();
                let with = std::path::PathBuf::from(std::env::var_os("SPOILED_WITH").unwrap());
                in_its_trial();
                std::fs::rename(&file, with.with_extension("was")).unwrap();
                std::fs::copy(with, &file).unwrap();
            }
            "ends with an error" => return ExitCode::from(3),
            "is another" => println!("{}", version::mark("ffffffffffff")),
            // As every program of before the trial.
            "knows no trial" => println!("{}", version::words()),
            _ => in_its_trial(),
        }
        return ExitCode::SUCCESS;
    }
    interrupt::listen();
    interrupt::ignore();
    println!(
        "stand-in {} runs, from an update: {}, given: {:?}",
        version::code_id().unwrap_or_default(),
        std::env::var_os(swap::FROM_UPDATE).is_some(),
        std::env::args().skip(1).collect::<Vec<_>>()
    );
    // Until the test lets it end.
    let _ = std::io::stdin().lines().next();
    ExitCode::from(7)
}
