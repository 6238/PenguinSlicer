use std::sync::Arc;

use super::fakes::{FakeNetwork, Look, There, another, paired, recorded, tools};
use super::*;
use crate::fakes::FakeClock;
use crate::last_connection::By;
use crate::ports::Ports;

const SYSTEMS: [System; 3] = [System::Linux, System::Mac, System::Windows];
const PRINTER: &str = "192.168.1.40";
const ROUTER: &str = "192.168.1.1";
const OWN: Ipv4Addr = Ipv4Addr::new(192, 168, 1, 23);

fn is(mac: &str) -> Neighbour {
    Neighbour::Is(mac.into())
}

#[test]
fn each_systems_recorded_output_is_read() {
    for system in SYSTEMS {
        let row = row(system).unwrap();
        let read = |name: &str| recorded(system, name);
        assert_eq!(read_ping(row, Some(&read("ping_answered"))), Ping::Answered(Some(3)), "{system:?}");
        // "Reply from" of a host that cannot be reached, on Windows.
        assert_eq!(read_ping(row, Some(&read("ping_silent"))), Ping::Silent, "{system:?}");
        let neighbours = read("neighbours");
        let neighbour = |address, renewed| read_neighbour(row, Some(&neighbours), address, renewed);
        assert_eq!(neighbour(ROUTER, true), is("02:00:00:00:00:01"), "{system:?}");
        assert_eq!(neighbour(PRINTER, false), Neighbour::Nobody, "{system:?}");
        // The old entry counts where the system does not say that it is one, once the ping renewed it.
        let expected = if system == System::Mac { is("02:00:00:4f:2a:01") } else { Neighbour::Nobody };
        assert_eq!(neighbour(PRINTER, true), expected, "{system:?}");
        assert_eq!(neighbour("192.168.1.41", true), Neighbour::Nobody, "{system:?}");
        assert_eq!(neighbour("192.168.1.4", true), Neighbour::Nobody, "a longer address is another");
        assert_eq!(read_prefix(row, Some(&read("network")), OWN), Some(24), "{system:?}");
        assert_eq!(read_prefix(row, Some(&read("network")), [10, 0, 0, 57].into()), None, "{system:?}");
        assert_eq!(read_router(row, Some(&read("route"))).as_deref(), Some(ROUTER), "{system:?}");
    }
}

#[test]
fn an_output_that_is_missing_or_not_understood_says_nothing() {
    for system in SYSTEMS {
        let row = row(system).unwrap();
        for output in [None, Some("Zugriff verweigert.\n"), Some("\u{fffd}\u{fffd} 1\n")] {
            assert_eq!(read_ping(row, output), Ping::NotRead);
            assert_eq!(read_prefix(row, output, OWN), None);
            assert_eq!(read_router(row, output), None);
            // Linux's prints nothing of an address it does not hold.
            if system != System::Linux || output.is_none() {
                assert_eq!(read_neighbour(row, output, PRINTER, true), Neighbour::NotRead);
            }
        }
        assert_eq!(read_ping(row, Some("")), Ping::NotRead);
    }
}

/// BELIEVED, each text: written from the tools' known form in German and French.
#[test]
fn another_language_of_windows_is_read_where_it_can_be_and_else_is_not_known() {
    let german = "\nPing wird ausgeführt für 192.168.1.40 mit 32 Bytes Daten:\n\
        Antwort von 192.168.1.40: Bytes=32 Zeit<1ms TTL=64\n";
    assert_eq!(read_ping(&WINDOWS, Some(german)), Ping::Answered(Some(1)));
    let italian = "Risposta da 192.168.1.40: byte=32 durata=3ms TTL=64\n";
    assert_eq!(read_ping(&WINDOWS, Some(italian)), Ping::Answered(None));
    let silent = "Zeit\u{fffd}berschreitung der Anforderung.\n\nPing-Statistik f\u{fffd}r 192.168.1.40:\n    \
        Pakete: Gesendet = 1, Empfangen = 0, Verloren = 1\n    (100% Verlust),\n";
    assert_eq!(read_ping(&WINDOWS, Some(silent)), Ping::Silent);

    // The standing is a word not known here: whether the entry counts is not known either.
    let table = "Internetadresse  Physische Adresse  Typ\n192.168.1.40  02-00-00-4f-2a-01  Erreichbar\n\
        192.168.1.1  02-00-00-00-00-01  Permanent\n";
    let neighbour = |address| read_neighbour(&WINDOWS, Some(table), address, true);
    assert_eq!(neighbour(PRINTER), Neighbour::NotRead);
    assert_eq!(neighbour(ROUTER), is("02:00:00:00:00:01"));
    // That the address is not in the table is the same in any language.
    assert_eq!(neighbour("192.168.1.41"), Neighbour::Nobody);

    let french = "   Adresse IPv4. . . . . . . . . . . . . .: 192.168.1.23(pr\u{fffd}f\u{fffd}r\u{fffd})\r\n   \
        Masque de sous-r\u{fffd}seau. . . . . . . . . : 255.255.252.0\r\n";
    assert_eq!(read_prefix(&WINDOWS, Some(french), OWN), Some(22));
}

#[test]
fn an_entry_of_several_and_a_hardware_address_that_is_none() {
    let table = "192.168.1.40  00-00-00-00-00-00  Reachable\n192.168.1.40  02-00-00-4f-2a-01  Stale\n\
        192.168.1.40  02-00-00-4f-2a-02  Reachable (Router)\n";
    assert_eq!(read_neighbour(&WINDOWS, Some(table), PRINTER, false), is("02:00:00:4f:2a:02"));
    let mac = |text: &str| read_neighbour(&MAC, Some(text), PRINTER, true);
    assert_eq!(mac("? (192.168.1.40) at (incomplete) on en0 ifscope [ethernet]\n"), Neighbour::Nobody);
    assert_eq!(mac("192.168.1.40 (192.168.1.40) -- no entry\n"), Neighbour::Nobody);
    let linux = |text: &str| read_neighbour(&LINUX, Some(text), PRINTER, true);
    assert_eq!(linux("192.168.1.40 dev eth0 lladdr 02:00:00:4f:2a:01 REACHABLE \n"), is("02:00:00:4f:2a:01"));
    assert_eq!(linux(""), Neighbour::Nobody);
    assert_eq!(
        linux("192.168.1.40 dev eth0 lladdr 02:00:00:4f:2a:01 REACHABLE proto x\n"),
        Neighbour::NotRead
    );
}

#[test]
fn a_network_mask_that_is_none_is_not_read() {
    let of = |mask: &str| {
        let output = format!("   IPv4 Address : 192.168.1.23\n   Subnet Mask : {mask}\n");
        read_prefix(&WINDOWS, Some(&output), OWN)
    };
    assert_eq!([of("255.255.255.128"), of("255.0.255.0"), of("255.255.255.300")], [Some(25), None, None]);
    let of =
        |hex: &str| read_prefix(&MAC, Some(&format!("inet 192.168.1.23 netmask 0x{hex} broadcast")), OWN);
    assert_eq!([of("fffffc00"), of("ff00ff00")], [Some(22), None]);
    assert_eq!(read_prefix(&LINUX, Some("inet 192.168.1.23/33 brd"), OWN), None);
}

struct Kit {
    clock: Arc<FakeClock>,
    network: Arc<FakeNetwork>,
    place: Place,
}

impl Kit {
    fn new(system: System, ping: &'static str) -> Self {
        let clock = FakeClock::new();
        let network = FakeNetwork::new(&clock);
        network.around().system = system;
        network.prints(tools(system, ping));
        let place = Place {
            host: PRINTER.into(),
            ports: Ports::default(),
            serial: paired().common_name,
            access_code: "73915820".into(),
            username: None,
        };
        Self { clock, network, place }
    }

    fn probe(&self, then: Option<&LastConnection>, reason: ConnectReason, took_s: u64) -> Probe {
        let asked =
            Asked { place: &self.place, then, reason: Some(reason), took_s: Some(took_s), port_limit_s: 5.0 };
        probe(&*self.network, &*self.clock, &asked)
    }
}

fn then() -> LastConnection {
    LastConnection {
        at: 0.0,
        by: By::Run,
        address: Some(OWN.to_string()),
        prefix: Some(24),
        router_mac: Some("02:00:00:00:00:01".into()),
        printer_mac: Some("02:00:00:4f:2a:01".into()),
        printer_address: Some(PRINTER.into()),
    }
}

#[test]
fn the_facts_are_read_by_each_systems_own_tools() {
    for system in SYSTEMS {
        let kit = Kit::new(system, "ping_answered");
        let facts = facts(&*kit.network, PRINTER, Printer::IsPinged);
        assert_eq!((facts.address.as_deref(), facts.prefix), (Some("192.168.1.23"), Some(24)));
        assert_eq!((facts.ping, &facts.router), (Ping::Answered(Some(3)), &is("02:00:00:00:00:01")));
        let looks = kit.network.looks();
        let row = row(system).unwrap();
        let asked = [
            argv(row.ping, PRINTER),
            argv(row.network, ""),
            argv(row.route, ""),
            argv(row.neighbours, ROUTER),
            argv(row.neighbours, PRINTER),
        ];
        assert_eq!(looks, asked.map(Look::Tool));
    }
    // One with no row gives its own address alone.
    let kit = Kit::new(System::Other, "ping_answered");
    let facts = facts(&*kit.network, PRINTER, Printer::IsPinged);
    assert_eq!(
        (facts.address.as_deref(), facts.prefix, facts.ping),
        (Some("192.168.1.23"), None, Ping::NotRead)
    );
    assert_eq!(kit.network.looks(), []);
}

#[test]
fn a_printer_on_another_network_or_by_its_name_has_no_hardware_address_here() {
    for host in ["10.0.0.40", "printer.local"] {
        let kit = Kit::new(System::Linux, "ping_answered");
        assert_eq!(facts(&*kit.network, host, Printer::HasAnswered).printer, Neighbour::NotRead);
    }
}

#[test]
fn the_probe_compares_with_the_last_connection() {
    let kit = Kit::new(System::Linux, "ping_silent");
    let then = then();
    let seen = kit.probe(Some(&then), ConnectReason::Timeout, 5);
    assert_eq!(
        (seen.status_port, seen.file_port, seen.ping),
        (PortSeen::Silent, PortSeen::Silent, Ping::Silent)
    );
    assert_eq!((seen.status_port_ms, seen.file_port_ms), (5000, 5000));
    assert_eq!((seen.same_network, seen.same_router, seen.device), (Some(true), Some(true), Device::Nobody));

    // The entry is a new one: the printer's, or another device's.
    let reachable = |mac: &'static str| {
        move |argv: &[String]| {
            let own = tools(System::Linux, "ping_answered")(argv);
            let entry = format!("{PRINTER} dev wlan0 lladdr {mac} REACHABLE\n");
            if argv.last().is_some_and(|last| last == PRINTER) && argv[1] == "neigh" {
                Some(entry)
            } else {
                own
            }
        }
    };
    kit.network.prints(reachable("02:00:00:4F:2A:01"));
    assert_eq!(kit.probe(Some(&then), ConnectReason::Timeout, 5).device, Device::Printer);
    kit.network.prints(reachable("02:00:00:4F:2A:02"));
    let seen = kit.probe(Some(&then), ConnectReason::Timeout, 5);
    assert_eq!((seen.device, seen.device_mac_now.as_deref()), (Device::Other, Some("02:00:00:4f:2a:02")));
    // Without the file there is nothing to compare with.
    let seen = kit.probe(None, ConnectReason::Timeout, 5);
    assert_eq!((seen.device, seen.same_network, seen.same_router), (Device::NotRead, None, None));

    // The computer is on another network, and then on one whose size was not read.
    kit.network.around().own = Some([10, 0, 0, 57].into());
    kit.network
        .prints(|argv| Some(if argv[1] == "-o" { "inet 10.0.0.57/24 brd".into() } else { String::new() }));
    let seen = kit.probe(Some(&then), ConnectReason::Timeout, 5);
    assert_eq!((seen.same_network, seen.address_now.as_deref()), (Some(false), Some("10.0.0.57")));
    kit.network.prints(|_| Some(String::new()));
    assert_eq!(kit.probe(Some(&then), ConnectReason::Timeout, 5).same_network, None);
}

#[test]
fn another_serial_number_there_is_read_without_a_login() {
    let kit = Kit::new(System::Linux, "ping_answered");
    kit.network.put(PRINTER, There::Shows(another()));
    let seen = kit.probe(None, ConnectReason::Tls, 0);
    assert_eq!((seen.status_port, seen.other_serial_end.as_deref()), (PortSeen::Open, Some("9C31")));
    assert!(!kit.network.looks().iter().any(|look| matches!(look, Look::Login(..))));
    kit.network.put(PRINTER, There::Shows(paired()));
    assert_eq!(kit.probe(None, ConnectReason::Tls, 0).other_serial_end, None);
    kit.network.put(PRINTER, There::Shows(Certificate { common_name: String::new(), ..paired() }));
    assert_eq!(kit.probe(None, ConnectReason::Tls, 0).other_serial_end, None);
}

#[test]
fn a_mac_is_asked_only_after_a_no_route_that_came_at_once() {
    let kit = Kit::new(System::Mac, "ping_silent");
    kit.network.put(PRINTER, There::NoRoute);
    kit.network.around().system_opens = true;
    let blocked = |reason, took_s| kit.probe(None, reason, took_s).blocked;
    assert_eq!(blocked(ConnectReason::NoRoute, 0), Some(true));
    assert_eq!(blocked(ConnectReason::NoRoute, 5), Some(false));
    assert_eq!(blocked(ConnectReason::Timeout, 0), None);
    kit.network.around().system = System::Windows;
    assert_eq!(blocked(ConnectReason::NoRoute, 0), None);
}

#[test]
fn what_a_port_did_is_told_only_when_it_is_known() {
    use std::io::ErrorKind as Kind;
    let of = |kind: Kind| PortSeen::of(&Err(Failure::Io(kind.into())));
    assert_eq!([of(Kind::ConnectionRefused), of(Kind::TimedOut)], [PortSeen::Refused, PortSeen::Silent]);
    assert_eq!([of(Kind::HostUnreachable), of(Kind::NetworkUnreachable)], [PortSeen::NoRoute; 2]);
    assert_eq!([of(Kind::PermissionDenied), of(Kind::AddrNotAvailable)], [PortSeen::NotRead; 2]);
    assert_eq!(PortSeen::of(&Err(Failure::Name("x".into()))), PortSeen::NotRead);
}

#[test]
fn an_address_leaves_the_computer_only_when_it_is_a_private_one() {
    for own in
        ["192.168.1.40", "10.0.0.57", "172.16.0.1", "169.254.1.1", "fe80::1%en0", "fd00::1", "printer.local"]
    {
        assert_eq!(travelling(own), own);
    }
    for own in ["203.0.113.7", "172.32.0.1", "100.64.0.5", "2001:db8::1"] {
        assert_eq!(travelling(own), "public");
    }
    // The same from every connector version, so that two runs can be compared.
    assert_eq!(digest("d3f8a61c09b27e450", Some("02:00:00:4F:2A:01")).as_deref(), Some("a41c5828e815"));
    assert_eq!(digest("d3f8a61c09b27e450", None), None);
}

#[test]
fn only_a_private_network_of_at_most_1022_addresses_is_searched() {
    let kit = Kit::new(System::Linux, "ping_silent");
    let of = |own: &str, prefix| to_search(&*kit.network, Some(own), Some(prefix)).len();
    assert_eq!([of("10.0.0.5", 22), of("10.0.0.5", 21), of("10.0.0.5", 0)], [1022, 0, 0]);
    assert_eq!([of("10.0.0.5", 30), of("10.0.0.5", 31), of("10.0.0.5", 32)], [2, 2, 1]);
    for own in ["172.16.4.5", "192.168.1.23"] {
        assert_eq!(of(own, 24), 254, "{own}");
    }
    // Some places give their computers public addresses: the others there are other people's.
    for own in ["8.8.4.23", "100.64.0.5", "169.254.1.5", "127.0.0.5", "fe80::1"] {
        assert_eq!(of(own, 24), 0, "{own}");
    }
    let of = |own, prefix| to_search(&*kit.network, own, prefix).len();
    assert_eq!([of(None, Some(24)), of(Some("10.0.0.5"), None)], [0, 0]);
    let all = to_search(&*kit.network, Some("192.168.1.23"), Some(24));
    assert_eq!((all[0].as_str(), all[253].as_str()), ("192.168.1.1", "192.168.1.254"));
}

fn search_for(kit: &Kit, serials: &[&str]) -> Vec<Search> {
    let addresses = to_search(&*kit.network, Some("192.168.1.23"), Some(24));
    let serials: Vec<_> = serials.iter().map(|serial| (*serial).to_owned()).collect();
    search(&*kit.network, &*kit.clock, &addresses, &serials, 8883, 1.0)
}

#[test]
fn a_search_looks_at_fifty_at_a_time_and_sends_nothing_more() {
    let kit = Kit::new(System::Linux, "ping_silent");
    let found = search_for(&kit, &["01P00A0000AAAA"]);
    // Six batches of a second each, the last of four addresses.
    assert_eq!(found, [Search { addresses: 254, took_ms: 6000, ..Search::default() }]);
    let looks = kit.network.looks();
    assert_eq!(looks.len(), 254);
    assert!(looks.iter().all(|look| matches!(look, Look::Certificate(_, 8883))));
}

#[test]
fn one_pass_looks_for_every_serial_and_ends_once_all_are_found() {
    let (ours, others) = (paired().common_name, another().common_name);
    let kit = Kit::new(System::Linux, "ping_silent");
    kit.network.put("192.168.1.61", There::Shows(another()));
    kit.network.put("192.168.1.70", There::Shows(paired()));
    let found = search_for(&kit, &[&ours, &others, "01P00A0000AAAA"]);
    let places: Vec<_> = found.iter().map(|one| one.found.as_deref()).collect();
    assert_eq!(places, [Some("192.168.1.70"), Some("192.168.1.61"), None]);
    // One that is searched for is no stranger.
    assert!(found.iter().all(|one| one.others.is_empty()));
    assert_eq!(kit.network.looks().len(), 254);

    let kit = Kit::new(System::Linux, "ping_silent");
    kit.network.put("192.168.1.2", There::Shows(paired()));
    kit.network.put("192.168.1.3", There::Shows(another()));
    kit.network.put("192.168.1.4", There::Refuses);
    let found = search_for(&kit, &[&ours]);
    assert_eq!(found[0].others, [("192.168.1.3".to_owned(), "9C31".to_owned())]);
    assert_eq!((found[0].found.as_deref(), kit.network.looks().len()), (Some("192.168.1.2"), 50));
}
