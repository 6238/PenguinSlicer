//! The network as this computer itself meets it.

use std::net::{IpAddr, UdpSocket};
use std::thread::{Builder, scope};

use super::Network;
use crate::connection_check;
use crate::connections::certificate::Certificate;
use crate::connections::{Failure, reach, secure, within};
use crate::faults::{carried, take};
use crate::ports::Place;
use crate::printer_values::STATUS_PORT;
use crate::system_check::{System, in_the_way, run_tool};

pub struct ThisComputer;

impl Network for ThisComputer {
    fn system(&self) -> System {
        System::HERE
    }

    fn open(&self, host: &str, port: u16, limit_s: f64) -> Result<(), Failure> {
        reach(host, port, &within(limit_s)).map(drop)
    }

    fn run(&self, argv: &[String], limit_s: f64) -> Option<String> {
        let ran = run_tool(argv, limit_s)?;
        // It could not do it. A tool that found nothing says so, or ends well.
        let failed = ran.output.is_empty() && ran.status != Some(0);
        (!failed).then_some(ran.output)
    }

    fn own_address(&self, host: &str) -> Option<IpAddr> {
        let any = if host.contains(':') { "[::]:0" } else { "0.0.0.0:0" };
        let socket = UdpSocket::bind(any).ok()?;
        // Sends nothing: the system only chooses the way there.
        socket.connect((host, STATUS_PORT)).ok()?;
        Some(socket.local_addr().ok()?.ip()).filter(|own| !own.is_unspecified())
    }

    fn system_opens(&self, host: &str, port: u16) -> bool {
        let no_route = Failure::Io(std::io::ErrorKind::HostUnreachable.into());
        let status = |argv: &[String], limit_s| run_tool(argv, limit_s)?.status;
        in_the_way(System::HERE, &no_route, host, port, status).is_some()
    }

    fn certificate(&self, host: &str, port: u16, limit_s: f64) -> Option<Certificate> {
        secure::read_certificate(host, port, limit_s).ok()
    }

    fn certificates(&self, hosts: &[String], port: u16, limit_s: f64) -> Vec<Option<Certificate>> {
        let look = |host: &String| self.certificate(host, port, limit_s);
        scope(|threads| {
            let look = &look;
            let started: Vec<_> = hosts
                .iter()
                .map(|host| {
                    let thread = Builder::new().name("search".into());
                    (host, thread.spawn_scoped(threads, move || carried(|| look(host))))
                })
                .collect();
            // Without a thread it is looked at here: an address is never passed over in silence.
            let ended = |(host, thread): (_, std::io::Result<_>)| match thread {
                Ok(thread) => std::thread::ScopedJoinHandle::join(thread).ok().and_then(take),
                Err(_) => look(host),
            };
            started.into_iter().map(ended).collect()
        })
    }

    fn log_in(&self, place: &Place) -> Result<(), Failure> {
        connection_check::try_access_code(place)
    }
}

#[cfg(test)]
mod tests {
    use std::net::TcpListener;

    use super::super::{
        Neighbour, Ping, PortSeen, argv, read_neighbour, read_ping, read_prefix, read_router, row,
    };
    use super::*;

    #[test]
    fn a_port_of_this_computer_is_open_or_refused() {
        let there = TcpListener::bind("127.0.0.1:0").unwrap();
        let open = there.local_addr().unwrap().port();
        let seen = |port| PortSeen::of(&ThisComputer.open("127.0.0.1", port, 10.0));
        assert_eq!(seen(open), PortSeen::Open);
        drop(there);
        assert_eq!(seen(open), PortSeen::Refused);
        assert_eq!(PortSeen::of(&ThisComputer.open("192.168.1..40", open, 10.0)), PortSeen::NotRead);
        assert_eq!(ThisComputer.own_address("127.0.0.1"), Some([127, 0, 0, 1].into()));
        assert_eq!(ThisComputer.own_address("no address"), None);
    }

    /// The letters and digits of any address made alike, since a build's log is public.
    fn masked(output: &str) -> String {
        let hex = regex_lite::Regex::new(r"[0-9a-fA-F]{1,4}([:-])").unwrap();
        hex.replace_all(output, "x$1").chars().map(|c| if c.is_ascii_digit() { '0' } else { c }).collect()
    }

    /// The one test that shows whether this system's own tools print what `row` reads: no recorded output
    /// can. They are asked of this computer itself, its table of neighbours and its routes, and send
    /// nothing beyond it. A Linux without the tools has nothing to show.
    #[test]
    fn this_systems_own_tools_are_read() {
        let row = row(System::HERE).unwrap();
        let run = |words, address: &str| ThisComputer.run(&argv(words, address), 30.0);
        let must = !cfg!(target_os = "linux");
        let check = |tool: &str, output: Option<String>, read: &dyn Fn(Option<&str>) -> bool| {
            let shown = output.as_deref().map(masked);
            assert!((output.is_none() && !must) || read(output.as_deref()), "{tool} printed: {shown:?}");
        };

        // The way to an address of the documentation is this computer's way out, when it has one.
        let Some(IpAddr::V4(own)) = ThisComputer.own_address("192.0.2.1") else {
            // The build's computers have one.
            assert!(std::env::var_os("GITHUB_ACTIONS").is_none(), "no way out of this computer");
            return;
        };
        let pinged = |output: Option<&str>| matches!(read_ping(row, output), Ping::Answered(Some(_)));
        check("ping", run(row.ping, &own.to_string()), &pinged);
        check("network", run(row.network, ""), &|output| read_prefix(row, output, own).is_some());
        let routes = run(row.route, "");
        check("route", routes.clone(), &|output| read_router(row, output).is_some());
        if let Some(router) = read_router(row, routes.as_deref()) {
            let read =
                |output: Option<&str>| read_neighbour(row, output, &router, true) != Neighbour::NotRead;
            check("neighbours", run(row.neighbours, &router), &read);
        }
    }
}
