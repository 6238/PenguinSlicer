//! The test build: a connector that speaks the wire (src/wire.rs). It is never released. Its arguments
//! are the names of the faults to plant in it (src/planted.rs).

fn main() {
    penguinslicer_connector::wire::speak(std::env::args().skip(1))
}
