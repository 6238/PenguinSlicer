//! PenguinSlicer's printer connector as one executable (README.md).
//!
//! `commands` reads what was typed, brings the program up to date and starts `joined`, which puts the
//! parts together. The modules keep the Python connector's names where they port one.

// The program and its way to a user.
pub mod commands;
pub mod interrupt;
pub mod joined;
pub mod pair;
pub mod run_lock;
pub mod screen;
pub mod settings;
pub mod signed;
pub mod status;
pub mod swap;
pub mod trial;
pub mod typed;
pub mod update;
pub mod update_when_idle;
pub mod version;
#[cfg(feature = "test-build")]
pub mod wire;

// What the parts below stand on.
#[cfg(any(test, feature = "test-build"))]
pub mod fakes;
pub mod faults;
pub mod limits;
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
pub mod sliced_file;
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
pub mod prusalink_report;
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
