//! What a report says of the computer: its system, the system's version, its processor, and what the
//! connector is written in, from `telemetry.py`. `Rust` there tells who has moved from the Python
//! connector.

#[cfg(unix)]
use std::ffi::CStr;

use serde_json::json;

use crate::ports::Fields;

const MOST_CHARS: usize = 64;

/// `Rust` and the compiler's version, from the file that fixes it.
fn runtime() -> String {
    let toolchain = include_str!("../rust-toolchain.toml");
    let version = toolchain.lines().find_map(|line| line.strip_prefix("channel = "));
    format!("Rust {}", version.unwrap_or_default().trim_matches('"'))
}

/// `platform` of a request with reports.
pub fn facts() -> Fields {
    let (os, version, machine) = system();
    let text = |text: String| {
        let text: String = text.chars().take(MOST_CHARS).collect();
        if text.is_empty() { "unknown".into() } else { text }
    };
    let facts = json!({
        "os": text(os),
        "os_version": text(version),
        "machine": text(machine),
        "runtime": text(runtime()),
    });
    serde_json::from_value(facts).expect("an object")
}

/// The system in the Python connector's word, its version and its processor.
#[cfg(unix)]
fn system() -> (String, String, String) {
    // The system ends each with a zero.
    let text =
        |field: &[libc::c_char]| unsafe { CStr::from_ptr(field.as_ptr()) }.to_string_lossy().into_owned();
    let mut names: libc::utsname = unsafe { std::mem::zeroed() };
    if unsafe { libc::uname(&mut names) } != 0 {
        return (std::env::consts::OS.into(), String::new(), std::env::consts::ARCH.into());
    }
    let (version, machine) = (text(&names.release), text(&names.machine));
    #[cfg(target_os = "macos")]
    return ("macOS".into(), mac_version().unwrap_or(version), machine);
    #[cfg(not(target_os = "macos"))]
    (text(&names.sysname), version, machine)
}

/// `14.6`: `uname` gives the kernel's.
#[cfg(target_os = "macos")]
fn mac_version() -> Option<String> {
    let (mut text, mut length) = ([0u8; 32], 32);
    let name = c"kern.osproductversion";
    let failed = unsafe {
        libc::sysctlbyname(name.as_ptr(), text.as_mut_ptr().cast(), &mut length, std::ptr::null_mut(), 0)
    };
    let version = CStr::from_bytes_until_nul(&text).ok()?.to_str().ok()?;
    (failed == 0 && !version.is_empty()).then(|| version.to_owned())
}

#[cfg(windows)]
fn system() -> (String, String, String) {
    use windows_sys::Wdk::System::SystemServices::RtlGetVersion;
    use windows_sys::Win32::System::SystemInformation::OSVERSIONINFOW;

    // The one call that says the version to a program with no manifest.
    let mut version: OSVERSIONINFOW = unsafe { std::mem::zeroed() };
    version.dwOSVersionInfoSize = size_of::<OSVERSIONINFOW>() as u32;
    unsafe { RtlGetVersion(&mut version) };
    let version = format!("{}.{}.{}", version.dwMajorVersion, version.dwMinorVersion, version.dwBuildNumber);
    let machine = std::env::var("PROCESSOR_ARCHITECTURE").unwrap_or_else(|_| std::env::consts::ARCH.into());
    ("Windows".into(), version, machine)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_computer_is_told_in_four_words() {
        let facts = facts();
        assert_eq!(facts.keys().collect::<Vec<_>>(), ["os", "os_version", "machine", "runtime"]);
        let os = facts["os"].as_str().unwrap();
        assert_eq!(os.to_lowercase(), std::env::consts::OS);
        assert!(facts["os_version"].as_str().unwrap().contains('.'), "{facts:?}");
        assert!(facts["runtime"].as_str().unwrap().starts_with("Rust 1."), "{facts:?}");
    }
}
