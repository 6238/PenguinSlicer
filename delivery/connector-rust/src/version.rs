//! Which code this is: the code id and the build time, put in by scripts/build.sh.
//!
//! Both sit in one stamp inside the file, `penguinslicer-connector code <code id> built
//! <build time>`. The deploy command looks for its first part in each file it is given, and
//! the update's tests write another code id over it, so the program reads the stamp from the
//! file as it lies in memory and keeps no second copy of it.

const NAME: &str = "penguinslicer-connector code ";
const BUILT: &str = " built ";
pub const CODE_LEN: usize = 12;
const TIME_LEN: usize = 20;
/// Neither was given: a build made by hand.
const NO_CODE: &str = "------------";
const NO_TIME: &str = "--------------------";

const CODE: &str = match option_env!("PENGUIN_CONNECTOR_CODE") {
    Some(code) => code,
    None => NO_CODE,
};
const TIME: &str = match option_env!("PENGUIN_CONNECTOR_BUILT") {
    Some(time) => time,
    None => NO_TIME,
};

const LEN: usize = NAME.len() + CODE_LEN + BUILT.len() + TIME_LEN;

const fn stamp() -> [u8; LEN] {
    assert!(CODE.len() == CODE_LEN, "PENGUIN_CONNECTOR_CODE is twelve hexadecimal digits");
    assert!(TIME.len() == TIME_LEN, "PENGUIN_CONNECTOR_BUILT is of the form 2026-12-23T16:00:00Z");
    let parts = [NAME.as_bytes(), CODE.as_bytes(), BUILT.as_bytes(), TIME.as_bytes()];
    let mut out = [0; LEN];
    let (mut at, mut part) = (0, 0);
    while part < parts.len() {
        let mut i = 0;
        while i < parts[part].len() {
            out[at] = parts[part][i];
            at += 1;
            i += 1;
        }
        part += 1;
    }
    out
}

#[used]
static STAMP: [u8; LEN] = stamp();

fn read_stamp() -> String {
    // Volatile, so that the compiler never answers with the stamp it knew while building.
    let bytes = unsafe { std::ptr::read_volatile(&raw const STAMP) };
    String::from_utf8_lossy(&bytes).into_owned()
}

/// Whether this is a code id: twelve lowercase hexadecimal digits.
pub fn is_code_id(text: &str) -> bool {
    text.len() == CODE_LEN && text.bytes().all(|b| matches!(b, b'0'..=b'9' | b'a'..=b'f'))
}

/// Whether this is a build time: `2026-12-23T16:00:00Z`. Of two, the later sorts after the earlier.
pub fn is_build_time(text: &str) -> bool {
    const FORM: &[u8; TIME_LEN] = b"0000-00-00T00:00:00Z";
    let fits = |(own, form): (u8, &u8)| if *form == b'0' { own.is_ascii_digit() } else { own == *form };
    text.len() == TIME_LEN && text.bytes().zip(FORM).all(fits)
}

/// This program's code id; None when it was not packed.
pub fn code_id() -> Option<String> {
    let stamp = read_stamp();
    let code = &stamp[NAME.len()..NAME.len() + CODE_LEN];
    is_code_id(code).then(|| code.to_owned())
}

/// This program's build time, in UTC; None when it was not packed.
pub fn build_time() -> Option<String> {
    let stamp = read_stamp();
    let time = &stamp[LEN - TIME_LEN..];
    (code_id().is_some() && time != NO_TIME).then(|| time.to_owned())
}

/// The mark each file of a connector version carries, for one code id. It is also the first
/// line of the `version` command, which a program about to be replaced reads from the new
/// one: that line never changes its form.
pub fn mark(code: &str) -> String {
    format!("{}{code}", &read_stamp()[..NAME.len()])
}

/// What the `version` command prints.
pub fn words() -> String {
    match code_id() {
        None => "penguinslicer-connector, not packed: built by hand".to_owned(),
        Some(code) => {
            let built = build_time().unwrap_or_else(|| "at a time not known".to_owned());
            format!("{}\nbuilt {built}", mark(&code))
        }
    }
}

/// The code as a person reads it on the screen and in the log file.
pub fn code_words() -> String {
    match code_id() {
        None => "code not packed, built by hand".to_owned(),
        Some(code) => match build_time().as_deref().and_then(crate::dates::built) {
            Some(built) => format!("code {code}, built {built}"),
            None => format!("code {code}, build time not known"),
        },
    }
}

/// The User-Agent every request carries, in the form PenguinSlicer reads.
pub fn user_agent() -> String {
    match (code_id(), build_time()) {
        (Some(code), Some(time)) => format!("penguinslicer-connector/{code} (built {time})"),
        (Some(code), None) => format!("penguinslicer-connector/{code}"),
        (None, _) => "penguinslicer-connector/unpacked".to_owned(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_code_id_is_twelve_lowercase_hexadecimal_digits() {
        assert!(is_code_id("0123456789ab"));
        for wrong in ["", "0123456789a", "0123456789abc", "0123456789AB", "------------", "0123456789aé"] {
            assert!(!is_code_id(wrong), "{wrong}");
        }
    }

    #[test]
    fn the_mark_is_the_one_the_deploy_command_looks_for() {
        assert_eq!(mark("0123456789ab"), "penguinslicer-connector code 0123456789ab");
    }
}
