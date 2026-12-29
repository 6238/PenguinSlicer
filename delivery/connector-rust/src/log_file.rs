//! The log file, from `log_file.py`: what happened while `run` ran, on the connector's own computer,
//! also while PenguinSlicer could not be reached. Only `run` writes one: two programs that
//! move the same files stop each other on Windows. The printer's messages are never in it.
//!
//! Five files of 2 MB, the oldest going. It never stops the connector: what could not be written is
//! counted. When the files cannot be moved up (another program holds one), lines are written all the
//! same up to twice the size, and past it they are left out until the files can be moved again.

use std::fs::{self, File, OpenOptions};
use std::io::{self, Write};
use std::path::{Path, PathBuf};
use std::sync::{Mutex, PoisonError};

use crate::dates::stamp;

const NAME: &str = "connector.log";
const MAX_BYTES: u64 = 2_097_152;
const FILES: usize = 5;

type Rename = dyn Fn(&Path, &Path) -> io::Result<()> + Send + Sync;

pub struct LogFile {
    folder: PathBuf,
    max_bytes: u64,
    files: usize,
    rename: Box<Rename>,
    state: Mutex<State>,
}

#[derive(Default)]
struct State {
    file: Option<File>,
    size: u64,
    counts: Counts,
}

/// What went wrong so far.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Counts {
    pub failures: u64,
    /// Lines left out while the files could not be moved up.
    pub dropped: u64,
}

impl LogFile {
    /// In the settings folder's `logs`.
    pub fn new(folder: PathBuf) -> Self {
        Self::of(folder, MAX_BYTES, FILES, |from, to| fs::rename(from, to))
    }

    fn of(
        folder: PathBuf,
        max_bytes: u64,
        files: usize,
        rename: impl Fn(&Path, &Path) -> io::Result<()> + Send + Sync + 'static,
    ) -> Self {
        Self { folder, max_bytes, files, rename: Box::new(rename), state: Mutex::default() }
    }

    fn path(&self, index: usize) -> PathBuf {
        self.folder.join(if index == 0 { NAME.to_owned() } else { format!("{NAME}.{index}") })
    }

    /// One line, dated `wall`, the seconds since 1970. A text of several lines is made one.
    pub fn write(&self, wall: f64, text: &str) {
        let line = format!("{} {}\n", stamp(wall), one_line(text));
        let mut state = self.state.lock().unwrap_or_else(PoisonError::into_inner);
        if self.put(&mut state, line.as_bytes()).is_err() {
            state.counts.failures += 1;
            // The next line opens the file afresh.
            state.file = None;
        }
    }

    pub fn counts(&self) -> Counts {
        self.state.lock().unwrap_or_else(PoisonError::into_inner).counts
    }

    fn put(&self, state: &mut State, line: &[u8]) -> io::Result<()> {
        let mut file = match state.file.take() {
            Some(file) => file,
            None => {
                make_folder(&self.folder)?;
                self.open(state)?
            }
        };
        let after = state.size + line.len() as u64;
        if state.size > 0 && after > self.max_bytes {
            // Windows moves no open file.
            drop(file);
            let moved = self.move_up();
            file = self.open(state)?;
            if moved.is_err() {
                state.counts.failures += 1;
                if after > 2 * self.max_bytes {
                    state.counts.dropped += 1;
                    state.file = Some(file);
                    return Ok(());
                }
            }
        }
        file.write_all(line)?;
        state.size += line.len() as u64;
        state.file = Some(file);
        Ok(())
    }

    fn move_up(&self) -> io::Result<()> {
        for index in (1..self.files).rev() {
            let from = self.path(index - 1);
            if from.exists() {
                (self.rename)(&from, &self.path(index))?;
            }
        }
        Ok(())
    }

    fn open(&self, state: &mut State) -> io::Result<File> {
        let mut options = OpenOptions::new();
        options.append(true).create(true);
        #[cfg(unix)]
        std::os::unix::fs::OpenOptionsExt::mode(&mut options, 0o600);
        let file = options.open(self.path(0))?;
        state.size = file.metadata()?.len();
        Ok(file)
    }
}

/// For its owner alone, as its files are.
fn make_folder(folder: &Path) -> io::Result<()> {
    let mut builder = fs::DirBuilder::new();
    builder.recursive(true);
    #[cfg(unix)]
    std::os::unix::fs::DirBuilderExt::mode(&mut builder, 0o700);
    builder.create(folder)
}

/// Where Python's `splitlines` ends a line.
fn ends_a_line(letter: char) -> bool {
    matches!(
        letter,
        '\n' | '\r' | '\u{b}' | '\u{c}' | '\u{1c}'..='\u{1e}' | '\u{85}' | '\u{2028}' | '\u{2029}'
    )
}

/// The text's lines with a space between them.
pub fn one_line(text: &str) -> String {
    let text = text.replace("\r\n", "\n");
    text.strip_suffix(ends_a_line).unwrap_or(&text).split(ends_a_line).collect::<Vec<_>>().join(" ")
}

/// The text's first line.
pub fn first_line(text: &str) -> &str {
    text.split(ends_a_line).next().unwrap_or_default()
}

#[cfg(test)]
mod tests {
    use std::sync::Arc;
    use std::sync::atomic::{AtomicBool, Ordering};

    use super::*;
    use crate::fakes::Folder;

    const WALL: f64 = 1_789_300_000.0;

    /// The lines of a file without their dates.
    fn lines(path: &Path) -> Vec<String> {
        let text = fs::read_to_string(path).unwrap_or_default();
        text.lines().map(|line| line.splitn(3, ' ').last().unwrap().to_owned()).collect()
    }

    /// Those of every file, the oldest first.
    fn all(log: &LogFile) -> Vec<String> {
        (0..log.files).rev().flat_map(|index| lines(&log.path(index))).collect()
    }

    fn small(folder: &Folder, files: usize) -> LogFile {
        LogFile::of(folder.path().join("logs"), 200, files, |from, to| fs::rename(from, to))
    }

    fn line(number: usize) -> String {
        format!("line {number:03} {}", "x".repeat(40))
    }

    #[test]
    fn each_line_is_dated_and_is_one_line_whatever_it_holds() {
        let folder = Folder::new();
        let log = LogFile::new(folder.path().join("logs"));
        log.write(WALL, "PenguinSlicer is answering again — é");
        log.write(WALL + 61.0, "first\nsecond\r\nthird\u{2028}fourth\n");
        // Another run goes on in the same file.
        LogFile::new(folder.path().join("logs")).write(WALL, "");
        let dates = [WALL, WALL + 61.0, WALL].map(stamp);
        let expected = format!(
            "{} PenguinSlicer is answering again — é\n{} first second third fourth\n{} \n",
            dates[0], dates[1], dates[2]
        );
        assert_eq!(fs::read_to_string(log.path(0)).unwrap(), expected);
        assert_eq!(log.counts(), Counts::default());
    }

    #[test]
    fn past_its_size_the_files_move_up_and_the_newest_lines_are_kept_in_order() {
        for files in [5, 2] {
            let folder = Folder::new();
            let log = small(&folder, files);
            (0..60).for_each(|number| log.write(WALL, &line(number)));
            let kept = all(&log);
            assert_eq!(kept, (60 - kept.len()..60).map(line).collect::<Vec<_>>());
            assert_eq!(kept.len(), 2 * files);
            assert!((0..files).all(|index| fs::metadata(log.path(index)).unwrap().len() <= 200));
            assert!(!log.path(files).exists());
            assert_eq!(log.counts(), Counts::default());
        }
    }

    #[cfg(unix)]
    #[test]
    fn its_files_are_for_their_owner_alone() {
        use std::os::unix::fs::PermissionsExt;
        let folder = Folder::new();
        let log = small(&folder, 5);
        (0..9).for_each(|number| log.write(WALL, &line(number)));
        let mode = |path: &Path| fs::metadata(path).unwrap().permissions().mode() & 0o777;
        assert_eq!((mode(&log.folder), mode(&log.path(0)), mode(&log.path(2))), (0o700, 0o600, 0o600));
    }

    /// Another program holds a file, as happens on Windows.
    #[test]
    fn files_that_cannot_be_moved_grow_to_twice_the_size_and_lines_are_then_left_out() {
        let folder = Folder::new();
        let held = Arc::new(AtomicBool::new(true));
        let holds = held.clone();
        let log = LogFile::of(folder.path().join("logs"), 200, 5, move |from, to| {
            if holds.load(Ordering::Relaxed) { Err(io::Error::other("in use")) } else { fs::rename(from, to) }
        });
        (0..50).for_each(|number| log.write(WALL, &line(number)));
        let written = lines(&log.path(0));
        assert_eq!(written, (0..written.len()).map(line).collect::<Vec<_>>());
        let size = fs::metadata(log.path(0)).unwrap().len();
        assert!((201..=400).contains(&size), "{size}");
        assert_eq!(log.counts().dropped as usize, 50 - written.len());
        assert!(!log.path(1).exists());
        held.store(false, Ordering::Relaxed);
        log.write(WALL, "after");
        assert_eq!((lines(&log.path(0)), lines(&log.path(1))), (vec!["after".to_owned()], written));
    }

    #[test]
    fn a_folder_that_cannot_be_made_stops_nothing_and_is_tried_again() {
        let folder = Folder::new();
        let there = folder.path().join("there");
        fs::write(&there, "not a folder").unwrap();
        let log = LogFile::new(there.join("logs"));
        log.write(WALL, "one");
        log.write(WALL, "two");
        assert_eq!(log.counts().failures, 2);
        fs::remove_file(&there).unwrap();
        log.write(WALL, "three");
        assert_eq!((all(&log), log.counts().failures), (vec!["three".to_owned()], 2));
    }
}
