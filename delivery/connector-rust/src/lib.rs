//! PenguinSlicer's printer connector as one executable (README.md).
//!
//! Built so far: it starts, says what it is, reads the settings, takes the lock and brings
//! itself up to date. The parts of the port are here and tested, the run loop (`run_loop`) among them;
//! the command `run` does not put them together yet (docs/plans/2026-12-23-rust-connector-port-plan.md).
//! The modules keep the Python connector's names where they port one.

// The program and its way to a user.
pub mod commands;
pub mod interrupt;
pub mod run_lock;
pub mod screen;
pub mod settings;
pub mod swap;
pub mod update;
pub mod version;
#[cfg(feature = "test-build")]
pub mod wire;

// What the parts below stand on.
#[cfg(any(test, feature = "test-build"))]
pub mod fakes;
pub mod planted;
pub mod ports;
pub mod printer_values;
pub mod python_json;
pub mod secrets;
pub mod system;
pub mod timing;

// The run loop.
pub mod additions;
pub mod file_removal;
pub mod job;
pub mod print_sighting;
pub mod print_stop;
pub mod printer_run;
pub mod retrying;
pub mod run_loop;
pub mod start_hold;
pub mod start_record;
pub mod starting;
pub mod warning_answer;

// The printer's connections.
pub mod camera_pictures;
pub mod camera_reader;
pub mod chamber_light;
pub mod connection_check;
pub mod connections;

// What the connector hears, keeps and sends.
pub mod abilities;
pub mod computer;
pub mod dates;
pub mod last_connection;
pub mod log_file;
pub mod pairing;
pub mod paths;
pub mod print_names;
pub mod printer_link;
pub mod printer_messages;
pub mod printer_report;
pub mod relay_client;
pub mod settings_writer;
pub mod telemetry;
pub mod telling;
pub mod watches;

// Looking at the network.
pub mod connection_change;
pub mod looking;
pub mod observe;
pub mod outage;
pub mod system_check;
