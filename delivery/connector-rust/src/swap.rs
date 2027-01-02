//! Putting the new program in the place of this one, and starting it.
//!
//! A program is never written over: this one is renamed aside, then the new one is renamed into
//! its place. When the second rename fails, the first is undone. Windows lets a running
//! program be renamed and not deleted, so the one set aside is removed at the next
//! start, as every leftover of an update is.

use std::ffi::OsString;
use std::io;
use std::path::{Path, PathBuf};
use std::process::{Child, Command};

/// Set for the new program: it comes from an update and makes none itself in that start. A
/// variable and not an option, since a program that does not know it takes no harm from it.
pub const FROM_UPDATE: &str = "PENGUIN_CONNECTOR_FROM_UPDATE";

const NEW: &str = ".new-";
const OLD: &str = ".old-";
const RANDOM_BYTES: usize = 8;

/// A file name beside `program` that nothing has: `<name>.new-<16 digits>`, with `.exe` on
/// Windows.
pub fn new_name(program: &Path) -> io::Result<PathBuf> {
    beside(program, NEW)
}

pub fn old_name(program: &Path) -> io::Result<PathBuf> {
    beside(program, OLD)
}

fn stem(program: &Path) -> String {
    let name = program.file_name().unwrap_or_default().to_string_lossy();
    name.strip_suffix(std::env::consts::EXE_SUFFIX).unwrap_or(&name).to_owned()
}

fn beside(program: &Path, kind: &str) -> io::Result<PathBuf> {
    let mut random = [0u8; RANDOM_BYTES];
    getrandom::fill(&mut random).map_err(io::Error::other)?;
    let digits: String = random.iter().map(|b| format!("{b:02x}")).collect();
    let name = format!("{}{kind}{digits}{}", stem(program), std::env::consts::EXE_SUFFIX);
    Ok(program.with_file_name(name))
}

/// Whether `name` is one this module gives a file beside a program of that stem.
fn is_leftover(stem: &str, name: &str) -> bool {
    let Some(rest) = name.strip_prefix(stem) else { return false };
    let Some(rest) = rest.strip_prefix(NEW).or_else(|| rest.strip_prefix(OLD)) else { return false };
    let Some(digits) = rest.strip_suffix(std::env::consts::EXE_SUFFIX) else { return false };
    digits.len() == 2 * RANDOM_BYTES && digits.bytes().all(|b| b.is_ascii_hexdigit())
}

/// Remove what earlier updates left beside `program`. Called only while the lock is held. One
/// that cannot be removed (still running, on Windows) waits for the next start.
pub fn remove_leftovers(program: &Path) {
    let Some(folder) = program.parent() else { return };
    let stem = stem(program);
    for entry in std::fs::read_dir(folder).into_iter().flatten().flatten() {
        if is_leftover(&stem, &entry.file_name().to_string_lossy()) {
            let _ = std::fs::remove_file(entry.path());
        }
    }
}

pub type Rename<'a> = &'a mut dyn FnMut(&Path, &Path) -> io::Result<()>;

/// The two renames. On an error the program is where it was, unless `Lost`.
#[derive(Debug)]
pub enum NotSwapped {
    Kept(io::Error),
    /// Neither the second rename nor the way back worked: the program lies under this name.
    Lost(PathBuf),
}

pub fn swap(program: &Path, new: &Path, aside: &Path, rename: Rename) -> Result<(), NotSwapped> {
    rename(program, aside).map_err(NotSwapped::Kept)?;
    rename(new, program).map_err(|error| match rename(aside, program) {
        Ok(()) => NotSwapped::Kept(error),
        Err(_) => NotSwapped::Lost(aside.to_owned()),
    })
}

/// Undo a swap whose new program could not be started.
pub fn swap_back(program: &Path, new: &Path, aside: &Path, rename: Rename) -> Result<(), NotSwapped> {
    swap(program, aside, new, rename)
}

/// Start the program now at `program` with what this one was started with. It comes back only
/// when that program could not be started; on Windows this one first waits for it, and ends as it
/// ends.
#[cfg(unix)]
pub fn start(program: &Path, given: &[OsString]) -> io::Error {
    use std::os::unix::process::CommandExt;
    let mut command = Command::new(program);
    command.args(given).env(FROM_UPDATE, "1");
    match never_by_a_shell(&mut command) {
        Ok(()) => {
            let error = command.exec();
            // Rust gave SIGPIPE back to the system for the new program. This one goes on, and a pipe whose
            // reader is gone must not end it.
            // SAFETY: to ignore a signal runs no code.
            unsafe { libc::signal(libc::SIGPIPE, libc::SIG_IGN) };
            error
        }
        Err(error) => error,
    }
}

/// Start a program that this one only asks something: a system's tool, or a new program in its trial. No
/// shell takes part, and on Windows it is not in this program's window.
///
/// READ in Microsoft's source of the window (`ProcessCtrlEvents`, before Windows 11 26100): Ctrl-C goes to
/// the programs in it from the newest to the oldest, and to none after one that has just ended. So a tool
/// in the window took a Ctrl-C with it that came at its end, and the connector ran on (SEEN).
pub fn spawn_apart(command: &mut Command) -> io::Result<Child> {
    #[cfg(unix)]
    never_by_a_shell(command)?;
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        use windows_sys::Win32::System::Threading::CREATE_NO_WINDOW;
        command.creation_flags(CREATE_NO_WINDOW);
    }
    command.spawn()
}

/// Have the system itself start this command's program, whose path is whole. The calls Rust makes
/// for it otherwise (`execvp`, and `posix_spawnp` on a Mac) hand a file the system refuses to
/// `/bin/sh`, which would run whatever was downloaded as a script.
#[cfg(unix)]
fn never_by_a_shell(command: &mut Command) -> io::Result<()> {
    use std::collections::BTreeMap;
    use std::ffi::CString;
    use std::os::unix::ffi::OsStringExt;
    use std::os::unix::process::CommandExt;

    struct Given {
        texts: Vec<CString>,
        ends_with_null: Vec<*const libc::c_char>,
    }
    // SAFETY: the pointers are into `texts`, which moves with them and never changes.
    unsafe impl Send for Given {}
    unsafe impl Sync for Given {}
    impl Given {
        fn new(texts: impl Iterator<Item = OsString>) -> io::Result<Given> {
            let texts: Vec<_> = texts.map(|t| CString::new(t.into_vec())).collect::<Result<_, _>>()?;
            let ends_with_null = texts.iter().map(|t| t.as_ptr()).chain([std::ptr::null()]).collect();
            Ok(Given { texts, ends_with_null })
        }
    }

    let mut variables: BTreeMap<OsString, OsString> = std::env::vars_os().collect();
    for (name, value) in command.get_envs() {
        match value {
            Some(value) => variables.insert(name.to_owned(), value.to_owned()),
            None => variables.remove(name),
        };
    }
    let words = [command.get_program()].into_iter().chain(command.get_args()).map(OsString::from);
    let words = Given::new(words)?;
    let variables = Given::new(variables.into_iter().map(|(mut name, value)| {
        name.push("=");
        name.push(value);
        name
    }))?;
    // SAFETY: between the fork and the start only `execve` is called, on what was made before.
    unsafe {
        command.pre_exec(move || {
            let (words, variables) = (&words, &variables);
            libc::execve(
                words.texts[0].as_ptr(),
                words.ends_with_null.as_ptr(),
                variables.ends_with_null.as_ptr(),
            );
            Err(io::Error::last_os_error())
        });
    }
    Ok(())
}

#[cfg(windows)]
pub fn start(program: &Path, given: &[OsString]) -> io::Error {
    let mut child = match Command::new(program).args(given).env(FROM_UPDATE, "1").spawn() {
        Ok(child) => child,
        Err(error) => return error,
    };
    crate::interrupt::ignore();
    let ended = child.wait().ok().and_then(|status| status.code());
    if ended != Some(0) {
        crate::screen::keep_window();
    }
    std::process::exit(ended.unwrap_or(1));
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;

    struct Folder(PathBuf);

    impl Folder {
        fn new() -> Folder {
            let name = beside(&std::env::temp_dir().join("connector-swap"), NEW).unwrap();
            fs::create_dir(&name).unwrap();
            for (file, text) in [("program", "old"), ("new", "new")] {
                fs::write(name.join(file), text).unwrap();
            }
            Folder(name)
        }
        fn at(&self, name: &str) -> PathBuf {
            self.0.join(name)
        }
        fn holds(&self) -> Vec<(String, String)> {
            let mut found: Vec<_> = fs::read_dir(&self.0)
                .unwrap()
                .map(|e| e.unwrap())
                .map(|e| (e.file_name().into_string().unwrap(), fs::read_to_string(e.path()).unwrap()))
                .collect();
            found.sort();
            found
        }
        /// The swap with its `failing`-th renames refused.
        fn swap(&self, failing: &[usize]) -> Result<(), NotSwapped> {
            let mut turn = 0;
            swap(&self.at("program"), &self.at("new"), &self.at("aside"), &mut |from, to| {
                turn += 1;
                if failing.contains(&turn) { Err(io::Error::other("refused")) } else { fs::rename(from, to) }
            })
        }
    }

    impl Drop for Folder {
        fn drop(&mut self) {
            let _ = fs::remove_dir_all(&self.0);
        }
    }

    fn held(pairs: &[(&str, &str)]) -> Vec<(String, String)> {
        pairs.iter().map(|(a, b)| (a.to_string(), b.to_string())).collect()
    }

    #[cfg(unix)]
    #[test]
    fn after_a_start_that_failed_a_closed_pipe_still_does_not_end_the_connector() {
        let folder = Folder::new();
        start(&folder.at("not there"), &[]);
        // SAFETY: only asked what the signal does now.
        let now = unsafe {
            let mut now: libc::sigaction = std::mem::zeroed();
            libc::sigaction(libc::SIGPIPE, std::ptr::null(), &mut now);
            now.sa_sigaction
        };
        assert_eq!(now, libc::SIG_IGN);
    }

    #[test]
    fn the_new_program_takes_the_place_and_the_old_one_lies_aside() {
        let folder = Folder::new();
        folder.swap(&[]).unwrap();
        assert_eq!(folder.holds(), held(&[("aside", "old"), ("program", "new")]));
    }

    #[test]
    fn a_first_rename_that_fails_changes_nothing() {
        let folder = Folder::new();
        assert!(matches!(folder.swap(&[1]), Err(NotSwapped::Kept(_))));
        assert_eq!(folder.holds(), held(&[("new", "new"), ("program", "old")]));
    }

    #[test]
    fn a_second_rename_that_fails_puts_the_old_file_back() {
        let folder = Folder::new();
        assert!(matches!(folder.swap(&[2]), Err(NotSwapped::Kept(_))));
        assert_eq!(folder.holds(), held(&[("new", "new"), ("program", "old")]));
    }

    #[test]
    fn a_way_back_that_fails_too_names_where_the_program_lies() {
        let folder = Folder::new();
        let Err(NotSwapped::Lost(at)) = folder.swap(&[2, 3]) else { panic!("not lost") };
        assert_eq!(at, folder.at("aside"));
        assert_eq!(folder.holds(), held(&[("aside", "old"), ("new", "new")]));
    }

    #[test]
    fn a_new_program_that_does_not_start_is_swapped_back() {
        let folder = Folder::new();
        folder.swap(&[]).unwrap();
        swap_back(&folder.at("program"), &folder.at("new"), &folder.at("aside"), &mut |a, b| {
            fs::rename(a, b)
        })
        .unwrap();
        assert_eq!(folder.holds(), held(&[("new", "new"), ("program", "old")]));
    }

    #[test]
    fn a_file_the_system_refuses_is_never_run_as_a_script() {
        // In a process of its own: while one thread is in `execve`, Linux lets no other thread of the
        // process start one (EAGAIN), and the tests beside this one do.
        const ALONE: &str = "PENGUIN_TEST_ALONE";
        if std::env::var_os(ALONE).is_none() {
            let name = "swap::tests::a_file_the_system_refuses_is_never_run_as_a_script";
            let mut test = Command::new(std::env::current_exe().unwrap());
            let ran = test.args(["--exact", name, "--test-threads=1"]).env(ALONE, "1").output().unwrap();
            let said = String::from_utf8_lossy(&ran.stdout);
            assert!(ran.status.success() && said.contains("1 passed"), "{said}");
            return;
        }
        let folder = Folder::new();
        let bad = folder.at(&format!("bad{}", std::env::consts::EXE_SUFFIX));
        let marker = folder.at("marker");
        fs::write(&bad, format!("\necho run > '{}'\nexit 1\n", marker.display())).unwrap();
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            fs::set_permissions(&bad, fs::Permissions::from_mode(0o755)).unwrap();
        }
        // Were a shell to run it, this process would become that shell and end with its 1.
        let error = start(&bad, &[]);
        assert!(error.raw_os_error().is_some() && !marker.exists(), "{error}");
    }

    /// Only one in the window can keep a Ctrl-C from this program, so none of them is there.
    #[cfg(windows)]
    #[test]
    fn a_program_started_apart_is_not_in_this_window() {
        use std::io::{BufRead, BufReader};
        use std::process::Stdio;
        use windows_sys::Win32::System::Console::GetConsoleProcessList;

        let in_this_window = || {
            let mut programs = [0u32; 1024];
            // SAFETY: the call writes at most as many numbers as it is told there is room for.
            let count = unsafe { GetConsoleProcessList(programs.as_mut_ptr(), 1024) } as usize;
            programs[..count].to_vec()
        };
        if in_this_window().is_empty() {
            // The build's computers have one.
            assert!(std::env::var_os("GITHUB_ACTIONS").is_none(), "the tests run in no window");
            return;
        }
        let starts: [(fn(&mut Command) -> io::Result<Child>, bool); 2] =
            [(Command::spawn, true), (spawn_apart, false)];
        for (start, is_there) in starts {
            // It speaks, so it has its window by then, and waits for a line.
            let mut command = Command::new("cmd.exe");
            command
                .args(["/d", "/c", "echo here& set /p line="])
                .stdin(Stdio::piped())
                .stdout(Stdio::piped());
            let mut child = start(&mut command).unwrap();
            let mut said = String::new();
            BufReader::new(child.stdout.take().unwrap()).read_line(&mut said).unwrap();
            assert_eq!(said.trim_end(), "here");
            assert_eq!(in_this_window().contains(&child.id()), is_there);
            drop(child.stdin.take());
            child.wait().unwrap();
        }
    }

    #[test]
    fn only_names_an_update_gives_are_leftovers() {
        let exe = std::env::consts::EXE_SUFFIX;
        let is = |name: &str| is_leftover("connector", &format!("{name}{exe}"));
        assert!(is("connector.new-0123456789abcdef") && is("connector.old-0123456789abcdef"));
        for kept in [
            "connector",
            "connector.new-",
            "connector.new-0123",
            "connector.old-0123456789abcdeg",
            "other.new-0123456789abcdef",
            "connector.toml",
            "connector.new-0123456789abcdef0",
        ] {
            assert!(!is(kept), "{kept}");
        }
    }
}
