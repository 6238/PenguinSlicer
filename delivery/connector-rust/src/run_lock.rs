//! The lock that allows one run in a settings folder (the Python connector's
//! `pairing.RunLock`). Both connectors take the same lock on `run.lock`, so either refuses to
//! run beside the other: `flock` on Mac and Linux, and on Windows a lock of the file's first
//! byte, which is what Python's `msvcrt.locking` takes. The system lets it go when the
//! program ends, however it ends.

use std::fs::{File, OpenOptions};
use std::io;
use std::path::{Path, PathBuf};

pub const FILE: &str = "run.lock";

/// The lock, held until it is dropped.
#[derive(Debug)]
pub struct RunLock {
    file: File,
    home: PathBuf,
}

#[derive(Debug)]
pub enum NotTaken {
    /// Another run holds it.
    HeldElsewhere,
    /// The settings folder or the file cannot be made or opened.
    CannotOpen(io::Error),
}

impl RunLock {
    /// Take the lock of the settings folder `home`, making the folder when it is not there.
    pub fn take(home: &Path) -> Result<RunLock, NotTaken> {
        std::fs::create_dir_all(home).map_err(NotTaken::CannotOpen)?;
        let file = OpenOptions::new()
            .read(true)
            .append(true)
            .create(true)
            .open(home.join(FILE))
            .map_err(NotTaken::CannotOpen)?;
        match lock(&file) {
            Ok(()) => Ok(RunLock { file, home: home.to_owned() }),
            Err(error) if held_elsewhere(&error) => Err(NotTaken::HeldElsewhere),
            Err(error) => Err(NotTaken::CannotOpen(error)),
        }
    }

    /// The settings folder it locks.
    pub fn home(&self) -> &Path {
        &self.home
    }
}

impl Drop for RunLock {
    fn drop(&mut self) {
        unlock(&self.file);
    }
}

#[cfg(unix)]
fn lock(file: &File) -> io::Result<()> {
    use std::os::fd::AsRawFd;
    match unsafe { libc::flock(file.as_raw_fd(), libc::LOCK_EX | libc::LOCK_NB) } {
        0 => Ok(()),
        _ => Err(io::Error::last_os_error()),
    }
}

#[cfg(unix)]
fn unlock(file: &File) {
    use std::os::fd::AsRawFd;
    unsafe { libc::flock(file.as_raw_fd(), libc::LOCK_UN) };
}

#[cfg(unix)]
fn held_elsewhere(error: &io::Error) -> bool {
    error.kind() == io::ErrorKind::WouldBlock
}

#[cfg(windows)]
fn lock(file: &File) -> io::Result<()> {
    use std::os::windows::io::AsRawHandle;
    use windows_sys::Win32::Storage::FileSystem::LockFile;
    match unsafe { LockFile(file.as_raw_handle(), 0, 0, 1, 0) } {
        0 => Err(io::Error::last_os_error()),
        _ => Ok(()),
    }
}

#[cfg(windows)]
fn unlock(file: &File) {
    use std::os::windows::io::AsRawHandle;
    use windows_sys::Win32::Storage::FileSystem::UnlockFile;
    unsafe { UnlockFile(file.as_raw_handle(), 0, 0, 1, 0) };
}

#[cfg(windows)]
fn held_elsewhere(error: &io::Error) -> bool {
    use windows_sys::Win32::Foundation::ERROR_LOCK_VIOLATION;
    error.raw_os_error() == Some(ERROR_LOCK_VIOLATION as i32)
}
