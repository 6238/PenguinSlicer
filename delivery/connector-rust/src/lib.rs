//! PenguinSlicer's printer connector as one executable (README.md).
//!
//! Built so far: it starts, says what it is, reads the settings, takes the lock and brings
//! itself up to date. The modules keep the Python connector's names where they port one.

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
