//! The limits of real time: on a wait for the network, a printer or another program, and on the age of what
//! was heard. Each is given in seconds where it is used, and passes through here.
//!
//! A limit ends something that may still have come, so one that passes on a slow computer would decide a
//! test. In the tests a limit of a second or more is therefore none: what is waited for comes, however late.
//! The modules' own tests are always so, and a program of the feature `test-build` is with
//! PENGUIN_CONNECTOR_LIMITS=off in its environment. The file that users get is built without that feature: it
//! does not know the variable, and scripts/build.sh holds every built file to that. A shorter limit stays: a test gives one where it is the limit that must pass, for something
//! that never comes.
//!
//! The joined suite runs a program of that feature so, as it takes the same limits out of the Python
//! connector (`together/joined/unhurried.py`).

use std::time::Duration;

use crate::ports::length;

/// As good as none: thirty years, which every system's own waits can still count.
pub const NONE_S: f64 = 1e9;

/// Whether the environment says that there are none. It says nothing to the modules' own tests.
#[cfg(all(feature = "test-build", not(test)))]
pub fn off() -> bool {
    use std::sync::LazyLock;
    static OFF: LazyLock<bool> =
        LazyLock::new(|| std::env::var_os("PENGUIN_CONNECTOR_LIMITS").is_some_and(|word| word == "off"));
    *OFF
}

/// Never, in the connector that users get.
#[cfg(any(test, not(feature = "test-build")))]
pub fn off() -> bool {
    false
}

fn seconds_when(off: bool, limit_s: f64) -> f64 {
    if off && limit_s >= 1.0 { NONE_S } else { limit_s }
}

/// The limit to hold on `ports::Clock`. The modules' own tests move that clock, so there it stays.
pub fn seconds(limit_s: f64) -> f64 {
    seconds_when(off(), limit_s)
}

/// The limit on a wait by the system.
pub fn limit(limit_s: f64) -> Duration {
    length(seconds_when(cfg!(test) || off(), limit_s))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_limit_is_as_given_and_none_where_the_limits_are_off() {
        assert_eq!([0.05, 1.0, 20.0].map(|limit_s| seconds_when(false, limit_s)), [0.05, 1.0, 20.0]);
        assert_eq!([0.05, 1.0, 20.0].map(|limit_s| seconds_when(true, limit_s)), [0.05, NONE_S, NONE_S]);
        assert!(!off() && seconds(20.0) == 20.0);
    }
}
