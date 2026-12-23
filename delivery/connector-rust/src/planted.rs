//! The faults the test build can be told to have, so that the tests of the harness show they catch each
//! (docs/plans/2026-12-23-rust-connector-plan.md, "Planted faults"). In a released build there are none:
//! `has` is then always false, and the compiler leaves each fault out.

#[cfg(any(test, feature = "test-build"))]
use std::collections::BTreeSet;

macro_rules! faults {
    ($($name:ident = $word:literal;)*) => {
        $(pub const $name: &str = $word;)*
        #[cfg(any(test, feature = "test-build"))]
        const ALL: &[&str] = &[$($name),*];
    };
}

faults! {
    SKIP_THE_NOTE = "skip-the-note";
    SKIP_THE_LOOK_AFTER_THE_GATE = "skip-the-look-after-the-gate";
    START_AFTER_THE_GATES_NO = "start-after-the-gates-no";
    RAISED_START_IS_REFUSED = "raised-start-is-refused";
    EVIDENCE_OF_AN_EARLIER_PRINT = "evidence-of-an-earlier-print";
    STOP_SENT_AGAIN = "stop-sent-again";
    WARNING_ANSWER_SENT_AGAIN = "warning-answer-sent-again";
    PAUSE_ANSWERED_AGAIN = "pause-answered-again";
    WARNING_ANSWER_ON_AN_OLD_REPORT = "warning-answer-on-an-old-report";
    WARNING_ANSWER_FOR_ANOTHER_PAUSE = "warning-answer-for-another-pause";
    WARNING_ANSWER_AFTER_A_STOP = "warning-answer-after-a-stop";
    STOP_FOR_ANOTHER_WATCH = "stop-for-another-watch";
}

/// The faults planted in this connector.
#[derive(Clone, Debug, Default)]
pub struct Planted {
    #[cfg(any(test, feature = "test-build"))]
    faults: BTreeSet<&'static str>,
}

impl Planted {
    /// An error names a fault there is none of.
    #[cfg(any(test, feature = "test-build"))]
    pub fn these(names: impl IntoIterator<Item = String>) -> Result<Self, String> {
        let known = |name: String| ALL.iter().find(|own| **own == name).copied().ok_or(name);
        Ok(Self { faults: names.into_iter().map(known).collect::<Result<_, _>>()? })
    }

    #[cfg(any(test, feature = "test-build"))]
    pub fn has(&self, fault: &str) -> bool {
        self.faults.contains(fault)
    }

    #[cfg(not(any(test, feature = "test-build")))]
    #[inline(always)]
    pub fn has(&self, _: &str) -> bool {
        false
    }
}
