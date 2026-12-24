//! The files of the settings folder, and how one is written, from `paths.py`. Both connectors keep
//! the same files there, so a user moves from one to the other, and back, with nothing to do.

use std::ffi::OsString;
use std::fs::{self, File, OpenOptions};
use std::io::{self, Write};
use std::path::{Path, PathBuf};

use crate::settings;

/// The settings folder.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Home(pub PathBuf);

impl Home {
    pub fn settings(&self) -> PathBuf {
        self.0.join(settings::FILE)
    }

    /// The pairing code on offer, until its token is collected.
    pub fn pairing_code(&self) -> PathBuf {
        self.0.join("pairing-code.json")
    }

    /// Sliced files on their way to a printer.
    pub fn downloads(&self) -> PathBuf {
        self.0.join("downloads")
    }

    /// The note of a start whose outcome the printer has not shown yet.
    pub fn start_record(&self) -> PathBuf {
        self.0.join("start.json")
    }

    pub fn logs(&self) -> PathBuf {
        self.0.join("logs")
    }

    /// The mark by which the next run knows whether the last one stopped on purpose.
    pub fn running(&self) -> PathBuf {
        self.0.join("running")
    }
}

/// Write a file whole, for its owner alone: a second file beside it, flushed to the disk, then
/// renamed over the old one. The folder is made when it is not there. On an error the old file is
/// as it was, and the second one is gone.
pub fn write_whole(path: &Path, bytes: &[u8]) -> io::Result<()> {
    if let Some(folder) = path.parent() {
        fs::create_dir_all(folder)?;
    }
    let mut second = OsString::from(path);
    second.push(".tmp");
    let second = PathBuf::from(second);
    let written = private(&second).and_then(|mut file| {
        file.write_all(bytes)?;
        file.sync_all()?;
        // Windows renames no file over another while either is open.
        drop(file);
        fs::rename(&second, path)
    });
    if written.is_err() {
        let _ = fs::remove_file(&second);
    }
    written
}

/// An empty file that only its owner can read, also when one was there and was looser.
fn private(path: &Path) -> io::Result<File> {
    let mut options = OpenOptions::new();
    options.write(true).create(true).truncate(true);
    #[cfg(unix)]
    std::os::unix::fs::OpenOptionsExt::mode(&mut options, 0o600);
    let file = options.open(path)?;
    #[cfg(unix)]
    file.set_permissions(std::os::unix::fs::PermissionsExt::from_mode(0o600))?;
    Ok(file)
}

/// A folder for the connector's files alone, made when it is not there. One left looser by an earlier
/// version is closed to others when that can be done.
pub fn own_folder(path: &Path) -> io::Result<()> {
    fs::create_dir_all(path)?;
    #[cfg(unix)]
    let _ = fs::set_permissions(path, std::os::unix::fs::PermissionsExt::from_mode(0o700));
    Ok(())
}

/// Remove a file. One that was never there is gone too.
pub fn remove(path: &Path) -> io::Result<()> {
    match fs::remove_file(path) {
        Err(error) if error.kind() != io::ErrorKind::NotFound => Err(error),
        _ => Ok(()),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::fakes::Folder;

    fn names(folder: &Path) -> Vec<String> {
        fs::read_dir(folder).unwrap().map(|entry| entry.unwrap().file_name().into_string().unwrap()).collect()
    }

    #[test]
    fn a_file_is_written_whole_into_a_folder_still_to_be_made() {
        let folder = Folder::new();
        let path = folder.path().join("home/a.json");
        write_whole(&path, b"one").unwrap();
        write_whole(&path, b"two").unwrap();
        assert_eq!(fs::read(&path).unwrap(), b"two");
        assert_eq!(names(&folder.path().join("home")), ["a.json"]);
        remove(&path).unwrap();
        remove(&path).unwrap();
        assert!(!path.exists());
    }

    #[cfg(unix)]
    #[test]
    fn only_its_owner_can_read_it_whatever_was_left_there() {
        use std::os::unix::fs::PermissionsExt;
        let folder = Folder::new();
        let path = folder.path().join("a.json");
        fs::write(folder.path().join("a.json.tmp"), "left by a run that was cut off").unwrap();
        write_whole(&path, b"one").unwrap();
        assert_eq!(fs::metadata(&path).unwrap().permissions().mode() & 0o777, 0o600);
        assert_eq!(fs::read(&path).unwrap(), b"one");
    }

    #[test]
    fn a_write_that_fails_leaves_no_second_file() {
        let folder = Folder::new();
        // A folder that is not empty stands where the file belongs, so the rename fails.
        let path = folder.path().join("a.json");
        fs::create_dir_all(path.join("inside")).unwrap();
        assert!(write_whole(&path, b"one").is_err());
        assert_eq!(names(folder.path()), ["a.json"]);
        assert!(remove(&path).is_err());
    }
}
