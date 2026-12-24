//! A panic on a thread that no runner started (`system::Threads` catches its own): told, or handed to
//! the thread that waits for the work, never lost with its thread.

use std::panic::{AssertUnwindSafe, catch_unwind};

use crate::system::{OnFault, fault_of, said};

/// Do `work`; a panic in it is told, and None.
pub fn told<T>(name: &str, on_fault: &OnFault, work: impl FnOnce() -> T) -> Option<T> {
    match catch_unwind(AssertUnwindSafe(work)) {
        Ok(done) => Some(done),
        Err(panic) => {
            // Nor does one in the telling go further.
            let _ = catch_unwind(AssertUnwindSafe(|| on_fault(name, &said(&*panic))));
            None
        }
    }
}

/// Do `work` for another thread; a panic in it as words for `take`.
pub fn carried<T>(work: impl FnOnce() -> T) -> Result<T, String> {
    catch_unwind(AssertUnwindSafe(work)).map_err(|panic| {
        let fault = fault_of(&*panic);
        let place = fault.place.map(|place| format!(" ({place})")).unwrap_or_default();
        format!("{}{place}", fault.message)
    })
}

/// What `carried` brought. Its panic goes on here, where whoever gave the work catches it.
pub fn take<T>(carried: Result<T, String>) -> T {
    carried.unwrap_or_else(|said| panic!("{said}"))
}

#[cfg(test)]
mod tests {
    use std::sync::mpsc::channel;
    use std::sync::{Arc, Mutex};

    use super::*;

    #[test]
    fn a_panic_is_told_and_goes_no_further() {
        let (tell, heard) = channel();
        let tell = Mutex::new(tell);
        let on_fault: OnFault = Arc::new(move |name: &str, said: &str| {
            tell.lock().unwrap().send(format!("{name}: {said}")).unwrap();
            panic!("one in the telling");
        });
        assert_eq!(told("one", &on_fault, || 1), Some(1));
        assert_eq!(told("two", &on_fault, || -> u8 { panic!("a fault") }), None);
        assert_eq!(heard.try_iter().collect::<Vec<_>>(), ["two: a fault"]);
    }

    #[test]
    fn a_panic_of_another_thread_goes_on_where_its_work_is_awaited() {
        let brought = |work: fn() -> u8| std::thread::spawn(move || carried(work)).join().unwrap();
        assert_eq!(take(brought(|| 1)), 1);
        let fault = catch_unwind(|| take(brought(|| panic!("a fault")))).unwrap_err();
        assert!(said(&*fault).starts_with("a fault"));
    }
}
