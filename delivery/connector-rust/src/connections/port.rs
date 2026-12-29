//! One printer's connections as a `ports::PrinterPort`: the status port kept up, and a visit to the
//! file port for each file.

use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

use serde_json::Value;

use super::status_port::StatusPort;
use super::{Heard, Waits, file_port};
use crate::ports::{
    Command, Hear, Place, PrinterPort, Removal, Sent, Upload, UploadError, Uploaded, Watching,
};
use crate::printer_values as values;
use crate::python_json;
use crate::system::OnFault;

pub struct Connections {
    waits: Waits,
    /// Told of a fault in the hearer.
    on_fault: OnFault,
    held: Mutex<Option<Held>>,
}

#[derive(Clone)]
struct Held {
    place: Place,
    heard: Arc<Heard>,
    status: Arc<StatusPort>,
}

impl Connections {
    pub fn new(waits: Waits, on_fault: OnFault) -> Self {
        Self { waits, on_fault, held: Mutex::default() }
    }

    fn held(&self) -> MutexGuard<'_, Option<Held>> {
        self.held.lock().unwrap_or_else(PoisonError::into_inner)
    }

    fn publish(&self, message: &Value, quality: u8) -> Sent {
        let held = self.held().clone();
        held.map_or(Sent::No, |held| held.status.publish(&python_json::text(message), quality))
    }
}

fn close(held: Option<Held>) {
    if let Some(held) = held {
        // First what is heard, or the end of the connection would be told as a loss.
        held.heard.close();
        held.status.close();
    }
}

impl PrinterPort for Connections {
    fn connect(&self, place: &Place, hear: Hear) {
        let before = self.held().take();
        close(before);
        let heard = Arc::new(Heard::new(hear, self.on_fault.clone()));
        // The first event may come before this is held, and its hearer asks through it.
        let mut held = self.held();
        let status = StatusPort::open(place.clone(), self.waits, heard.clone());
        let other = held.replace(Held { place: place.clone(), heard, status });
        drop(held);
        close(other);
    }

    fn disconnect(&self) {
        let held = self.held().take();
        close(held);
    }

    fn ask_report(&self) {
        self.publish(&values::whole_report_question(), 0);
    }

    fn ask_model(&self) {
        self.publish(&values::model_question(), 0);
    }

    fn upload(&self, upload: &Upload, watching: &Watching) -> Uploaded {
        let held = self.held().clone();
        match held {
            Some(held) => file_port::upload(&held.place, &self.waits, &held.heard, upload, watching),
            None => {
                let (sentence, detail) = ("not connected".into(), String::new());
                let outcome = Err(UploadError::Failed { sentence, detail });
                Uploaded { outcome, tls_version: None, listing: None }
            }
        }
    }

    fn delete(&self, folder: &str, name: &str) -> (Removal, String) {
        let held = self.held().clone();
        match held {
            Some(held) => {
                file_port::delete(&held.place, &self.waits, &held.heard, &format!("{folder}{name}"))
            }
            None => (Removal::Unconfirmed, "no connection: not connected".into()),
        }
    }

    fn send(&self, command: &Command) -> Sent {
        self.publish(&values::message(command), values::quality_of_service(command))
    }
}

impl Drop for Connections {
    fn drop(&mut self) {
        self.disconnect();
    }
}
