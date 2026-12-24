//! The waits between tries, from `retrying.py`: the one retry policy. After each failure the wait is
//! the one before it times the square root of two, from one second up to sixty, each spread by a tenth
//! either way at random. A failing request so makes at most twelve tries a minute.

pub const FIRST_WAIT_S: f64 = 1.0;
/// The longest wait. From there on a try is made this often.
pub const CEILING_S: f64 = 60.0;
/// So that connectors that lost PenguinSlicer at the same moment do not come back in step.
const SPREAD: f64 = 0.1;

/// The wait after the next failure, from the wait after this one.
pub fn next_wait(wait: f64) -> f64 {
    (wait * std::f64::consts::SQRT_2).min(CEILING_S)
}

/// `wait` spread by a draw from 0, the shortest, to 1.
pub fn spread(wait: f64, draw: f64) -> f64 {
    wait * (1.0 + SPREAD * (2.0 * draw.clamp(0.0, 1.0) - 1.0))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_waits_double_every_second_failure_up_to_the_ceiling() {
        let waits: Vec<_> = std::iter::successors(Some(FIRST_WAIT_S), |wait| Some(next_wait(*wait)))
            .take(14)
            .map(|wait| (wait * 100.0).round() / 100.0)
            .collect();
        let expected =
            [1.0, 1.41, 2.0, 2.83, 4.0, 5.66, 8.0, 11.31, 16.0, 22.63, 32.0, 45.25, CEILING_S, CEILING_S];
        assert_eq!(waits, expected);
    }

    #[test]
    fn a_draw_spreads_a_wait_a_tenth_either_way_and_no_further() {
        let spreads = [-1.0, 0.0, 0.5, 1.0, 9.0].map(|draw| spread(10.0, draw));
        assert_eq!(spreads, [9.0, 9.0, 10.0, 11.0, 11.0]);
    }

    #[test]
    fn one_failing_request_makes_at_most_twelve_tries_a_minute() {
        let mut tries = vec![0.0];
        let mut wait = FIRST_WAIT_S;
        for _ in 0..40 {
            tries.push(tries.last().unwrap() + spread(wait, 0.0));
            wait = next_wait(wait);
        }
        let most =
            tries.iter().map(|from| tries.iter().filter(|at| (0.0..60.0).contains(&(*at - from))).count());
        assert!(most.max().unwrap() <= 12);
    }
}
