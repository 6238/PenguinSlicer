//! The fixture's lines of the printer connector's screen.

pub const PAIRED: &str = "The printer connector is paired with PenguinSlicer.";
// "A quotation in a comment is not read."
fn paired(name: &str) -> String {
    format!("The printer connector is paired with \
             PenguinSlicer as {name}.")
}
