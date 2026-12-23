//! Whether something on this computer keeps it from the printer, from `system_check.py`, and the one
//! place that starts a system's own tool.
//!
//! A system is blamed only on evidence, never because a connection merely failed. SEEN of a Mac: a
//! refusal of "no route" that its own `nc` does not meet. Of Windows and Linux no evidence is known, so
//! nothing is found there.

use std::io::{ErrorKind, Read};
use std::path::PathBuf;
use std::process::{Child, Command, Stdio};
use std::sync::mpsc::channel;
use std::thread::Builder;
use std::time::Duration;

use crate::connections::{Failure, Left, within};
use crate::faults::{carried, take};

/// The longest a system's tool may take before it counts as saying nothing.
pub const TOOL_LIMIT_S: f64 = 5.0;
/// The most bytes read of what a tool prints. One that prints more was not read.
const MOST_OUTPUT: u64 = 1 << 20;

/// Which system this is.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum System {
    Windows,
    Mac,
    Linux,
    Other,
}

impl System {
    pub const HERE: Self = if cfg!(windows) {
        Self::Windows
    } else if cfg!(target_os = "macos") {
        Self::Mac
    } else if cfg!(target_os = "linux") {
        Self::Linux
    } else {
        Self::Other
    };

    /// Its name in the report `connection_checked`.
    pub fn word(self) -> &'static str {
        match self {
            Self::Windows => "windows",
            Self::Mac => "macos",
            Self::Linux => "linux",
            Self::Other => "other",
        }
    }
}

const MAC_SENTENCE: &str = "macOS is keeping the printer connector from reaching the printer. In System \
    Settings, Privacy & Security, Local Network, allow the app this window belongs to (Terminal or the one \
    you use). If this window belongs to a session (tmux, screen) that was started before you allowed it, \
    run the printer connector from a new window.";

/// The sentence that says what to do, when `system` is what kept this computer from `port` of `host`.
/// `status` runs a tool and gives its exit status, None when it was not there or did not end in time.
pub fn in_the_way(
    system: System,
    failure: &Failure,
    host: &str,
    port: u16,
    status: impl Fn(&[String], f64) -> Option<i32>,
) -> Option<&'static str> {
    let no_route = matches!(failure, Failure::Io(error) if error.kind() == ErrorKind::HostUnreachable);
    if system != System::Mac || !no_route {
        return None;
    }
    // A Mac lets its own program reach the local network while it keeps out a terminal that was not allowed.
    let nc = ["/usr/bin/nc", "-z", "-G", "3", host, &port.to_string()].map(str::to_owned);
    (status(&nc, TOOL_LIMIT_S) == Some(0)).then_some(MAC_SENTENCE)
}

/// `in_the_way` on this computer, as `connection_check::check` takes it.
pub fn in_the_way_here(failure: &Failure, host: &str, port: u16) -> Option<String> {
    let status = |argv: &[String], limit_s| run_tool(argv, limit_s)?.status;
    in_the_way(System::HERE, failure, host, port, status).map(str::to_owned)
}

/// What a tool did.
#[derive(Debug, PartialEq, Eq)]
pub struct Ran {
    /// None when a signal ended it.
    pub status: Option<i32>,
    /// What it printed. Its complaints are left out.
    pub output: String,
}

/// Run a system's tool with nothing in, for at most `limit_s`. None when it is not there, cannot be
/// started, or did not end in time. No shell takes part: the system starts the file itself.
pub fn run_tool(argv: &[String], limit_s: f64) -> Option<Ran> {
    let (name, given) = argv.split_first()?;
    let mut command = Command::new(whole_path(name)?);
    // Linux's tools speak the user's language otherwise.
    command.args(given).env("LC_ALL", "C");
    command.stdin(Stdio::null()).stdout(Stdio::piped()).stderr(Stdio::null());
    #[cfg(unix)]
    crate::swap::never_by_a_shell(&mut command).ok()?;
    let mut child = command.spawn().ok()?;
    let ran = carried(|| heard(&mut child, &within(limit_s)));
    if !matches!(ran, Ok(Some(_))) {
        let _ = child.kill();
        let _ = child.wait();
    }
    take(ran)
}

fn heard(child: &mut Child, left: Left) -> Option<Ran> {
    let printed = child.stdout.take()?;
    let (give, given) = channel();
    let read = move || {
        let mut bytes = Vec::new();
        let whole = printed.take(MOST_OUTPUT + 1).read_to_end(&mut bytes).is_ok();
        (whole && bytes.len() as u64 <= MOST_OUTPUT).then_some(bytes)
    };
    // Apart, since a read waits for as long as the tool stays silent.
    let read = move || drop(give.send(carried(read)));
    Builder::new().name("tool".into()).spawn(read).ok()?;
    let bytes = take(given.recv_timeout(left().ok()?).ok()?)?;
    let status = loop {
        if let Some(status) = child.try_wait().ok()? {
            break status.code();
        }
        // It has closed its output, so it is all but gone.
        std::thread::sleep(left().ok()?.min(Duration::from_millis(2)));
    };
    Some(Ran { status, output: String::from_utf8_lossy(&bytes).into_owned() })
}

/// Where a tool is: the system's own folders first, whatever the user's `PATH` says.
#[cfg(unix)]
fn whole_path(name: &str) -> Option<PathBuf> {
    let own = ["/usr/bin", "/bin", "/usr/sbin", "/sbin"].map(PathBuf::from);
    let path = std::env::var_os("PATH").unwrap_or_default();
    let others = std::env::split_paths(&path).filter(|folder| folder.is_absolute());
    // A whole path takes the place of the folder it is joined to.
    own.into_iter().chain(others).map(|folder| folder.join(name)).find(|file| file.is_file())
}

/// In the system's own folder alone. By its name alone Windows would look beside the connector
/// first, in a folder of downloads.
#[cfg(windows)]
fn whole_path(name: &str) -> Option<PathBuf> {
    use std::os::windows::ffi::OsStringExt;
    use windows_sys::Win32::System::SystemInformation::GetSystemDirectoryW;

    let mut folder = [0u16; 260];
    // SAFETY: the call writes at most as many letters as it is told there is room for.
    let length = unsafe { GetSystemDirectoryW(folder.as_mut_ptr(), folder.len() as u32) } as usize;
    let folder = folder.get(..length).filter(|folder| !folder.is_empty())?;
    let file = PathBuf::from(std::ffi::OsString::from_wide(folder)).join(format!("{name}.exe"));
    file.is_file().then_some(file)
}

#[cfg(test)]
mod tests {
    use std::cell::RefCell;
    use std::io;

    use super::*;

    const HOST: &str = "192.168.1.40";

    fn io(kind: ErrorKind) -> Failure {
        io::Error::from(kind).into()
    }

    /// The sentence, and what was asked of the tool.
    fn asked(
        system: System,
        failure: &Failure,
        status: Option<i32>,
    ) -> (Option<&'static str>, Vec<Vec<String>>) {
        let asked = RefCell::new(Vec::new());
        let found = in_the_way(system, failure, HOST, 8883, |argv, limit_s| {
            assert_eq!(limit_s, TOOL_LIMIT_S);
            asked.borrow_mut().push(argv.to_vec());
            status
        });
        (found, asked.into_inner())
    }

    #[test]
    fn a_mac_is_blamed_only_when_its_own_tool_opens_the_port() {
        let no_route = io(ErrorKind::HostUnreachable);
        let (found, tools) = asked(System::Mac, &no_route, Some(0));
        assert_eq!(found, Some(MAC_SENTENCE));
        assert_eq!(tools, [["/usr/bin/nc", "-z", "-G", "3", HOST, "8883"]]);
        // It does not open it either, was not there, or hung.
        for status in [Some(1), None] {
            assert_eq!(asked(System::Mac, &no_route, status).0, None);
        }
        for failure in [
            io(ErrorKind::ConnectionRefused),
            io(ErrorKind::TimedOut),
            io(ErrorKind::NetworkUnreachable),
            Failure::Name("x".into()),
        ] {
            assert_eq!(asked(System::Mac, &failure, Some(0)), (None, vec![]));
        }
    }

    #[test]
    fn no_other_system_is_blamed_or_asked() {
        for system in [System::Windows, System::Linux, System::Other] {
            for kind in [ErrorKind::HostUnreachable, ErrorKind::ConnectionRefused, ErrorKind::TimedOut] {
                assert_eq!(asked(system, &io(kind), Some(0)), (None, vec![]));
            }
        }
        let words = [System::Windows, System::Mac, System::Linux, System::Other].map(System::word);
        assert_eq!(words, ["windows", "macos", "linux", "other"]);
    }

    fn argv(words: &[&str]) -> Vec<String> {
        words.iter().map(|word| (*word).to_owned()).collect()
    }

    #[test]
    fn a_tool_that_is_not_there_says_nothing() {
        assert_eq!(run_tool(&argv(&["no-such-tool-of-any-system"]), 5.0), None);
        assert_eq!(run_tool(&[], 5.0), None);
    }

    #[cfg(unix)]
    #[test]
    fn a_tool_gives_its_words_and_its_status_and_is_ended_when_it_hangs() {
        let ran = run_tool(&argv(&["echo", "a; b $HOME"]), 30.0).unwrap();
        assert_eq!(ran, Ran { status: Some(0), output: "a; b $HOME\n".into() });
        assert_eq!(run_tool(&argv(&["false"]), 30.0), Some(Ran { status: Some(1), output: String::new() }));
        assert_eq!(run_tool(&argv(&["sleep", "3600"]), 0.02), None);
        // More than any tool says of a network.
        assert_eq!(run_tool(&argv(&["cat", "/dev/zero"]), 30.0), None);
    }

    /// `execvp` would hand such a file to a shell.
    #[cfg(unix)]
    #[test]
    fn a_file_that_is_no_program_is_not_run_by_a_shell() {
        use std::os::unix::fs::PermissionsExt;

        let folder = crate::fakes::Folder::new();
        let (file, made) = (folder.path().join("tool"), folder.path().join("made"));
        std::fs::write(&file, format!("echo run > '{}'\n", made.display())).unwrap();
        std::fs::set_permissions(&file, std::fs::Permissions::from_mode(0o755)).unwrap();
        assert_eq!(run_tool(&[file.to_str().unwrap().to_owned()], 30.0), None);
        assert!(!made.exists());
    }
}
