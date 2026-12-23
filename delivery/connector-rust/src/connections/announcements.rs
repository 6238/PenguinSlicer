//! A printer's announcements of itself on the network, heard while it does not answer at its
//! address. BELIEVED: the names of the lines in one, and where they are sent
//! (`printer_values::ANNOUNCED_PORT`, `ANNOUNCED_GROUP`). An unexpected name leaves a field empty.

use std::io;
use std::net::{Ipv4Addr, SocketAddr, UdpSocket};
use std::time::Duration;

use socket2::{Domain, Protocol, Socket, Type};

use crate::printer_values::ANNOUNCED_GROUP;

/// How long one wait for an announcement lasts, so that a listener looks whether it is to end.
const LOOK: Duration = Duration::from_secs(1);

/// What a printer says of itself.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Announced {
    pub serial: String,
    pub model: String,
    pub name: String,
    /// Where it came from.
    pub host: String,
}

/// The announcement in `data`. None when it names no serial number.
pub fn read(data: &[u8], host: &str) -> Option<Announced> {
    let said = String::from_utf8_lossy(data);
    let value = |name: &str| {
        // The last one of a name, as the Python connector reads them.
        let lines = said.lines().rev().filter_map(|line| line.split_once(':'));
        let found =
            lines.filter(|(own, _)| own.trim().eq_ignore_ascii_case(name)).map(|(_, value)| value.trim());
        found.map(str::to_owned).next().unwrap_or_default()
    };
    let serial =
        [value("usn"), value("devserial.bambu.com")].into_iter().find(|serial| !serial.is_empty())?;
    let (model, name) = (value("devmodel.bambu.com"), value("devname.bambu.com"));
    Some(Announced { serial, model, name, host: host.to_owned() })
}

/// Hears announcements on `port`, which other programs may hear too.
pub struct Listener(UdpSocket);

impl Listener {
    pub fn new(port: u16) -> io::Result<Self> {
        let socket = Socket::new(Domain::IPV4, Type::DGRAM, Some(Protocol::UDP))?;
        socket.set_reuse_address(true)?;
        socket.bind(&SocketAddr::from((Ipv4Addr::UNSPECIFIED, port)).into())?;
        let group: Ipv4Addr = ANNOUNCED_GROUP.parse().expect("an address");
        // Some networks refuse it, and deliver the announcements all the same.
        let _ = socket.join_multicast_v4(&group, &Ipv4Addr::UNSPECIFIED);
        socket.set_read_timeout(Some(LOOK))?;
        Ok(Self(socket.into()))
    }

    /// The next announcement. None when none came within a second, or what came is none.
    pub fn hear(&self) -> io::Result<Option<Announced>> {
        let mut data = [0; 4096];
        match self.0.recv_from(&mut data) {
            Ok((count, from)) => Ok(read(&data[..count], &from.ip().to_string())),
            // The last is Windows's word for a packet longer than the room for it.
            Err(error)
                if matches!(
                    error.kind(),
                    io::ErrorKind::WouldBlock | io::ErrorKind::TimedOut | io::ErrorKind::Interrupted
                ) || error.raw_os_error() == Some(10040) =>
            {
                Ok(None)
            }
            Err(error) => Err(error),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const SAID: &[u8] = b"NOTIFY * HTTP/1.1\r\nHost: 239.255.255.250:1990\r\nLocation: 127.0.0.1\r\n\
        USN: 0930SIM00000001\r\nDevModel.bambu.com: H2S\r\nDevName.bambu.com: Simulated H2S\r\n\r\n";

    #[test]
    fn an_announcement_is_heard_with_where_it_came_from() {
        let listener = Listener::new(0).unwrap();
        let port = listener.0.local_addr().unwrap().port();
        let printer = UdpSocket::bind("127.0.0.1:0").unwrap();
        printer.send_to(b"something else", ("127.0.0.1", port)).unwrap();
        printer.send_to(SAID, ("127.0.0.1", port)).unwrap();
        assert_eq!(listener.hear().unwrap(), None);
        let heard = listener.hear().unwrap().expect("the announcement");
        assert_eq!([&heard.serial, &heard.model], ["0930SIM00000001", "H2S"]);
        assert_eq!([&heard.name, &heard.host], ["Simulated H2S", "127.0.0.1"]);
    }

    #[test]
    fn one_that_names_no_serial_number_is_none() {
        assert_eq!(read(b"DevModel.bambu.com: H2S\r\nUSN:\r\n", "h"), None);
        assert_eq!(read(b"\xff\xfe\x00", "h"), None);
        let other = read(b"devserial.BAMBU.com : S1\nx", "h").unwrap();
        assert_eq!((other.serial.as_str(), other.name.as_str()), ("S1", ""));
    }
}
