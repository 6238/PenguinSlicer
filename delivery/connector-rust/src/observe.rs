//! What the connector sees of the network when a printer does not answer: the probe and the search
//! (README-details.md, "The probe" and "The search"), from `observe.py`.
//!
//! These are observations, and `outage.rs` concludes from them. What a system's tool did not say, or
//! said in words not known here, is `NotRead` and never a guess: a wrong explanation sends a person to
//! look in the wrong place.
//!
//! Each system's tools are read by its row of `row`. BELIEVED, every row, until the tools' real output
//! is recorded: `../connector/tests/fixtures/tools/README.md`. A pattern found wrong is mended here and
//! in the Python connector.

use std::net::{IpAddr, Ipv4Addr};

use regex_lite::{Captures, Regex};
use sha2::{Digest, Sha256};

use crate::connections::Failure;
use crate::connections::certificate::Certificate;
use crate::last_connection::LastConnection;
use crate::ports::{Clock, ConnectReason, Place};
use crate::system_check::{System, TOOL_LIMIT_S};

#[cfg(any(test, feature = "test-build"))]
pub mod fakes;
pub mod this_computer;

/// How long the ping waits for its echo.
const PING_LIMIT_S: f64 = 2.0;
/// CHOICE: the addresses of a search looked at together, and the most of a network that is searched.
pub const SEARCH_AT_ONCE: usize = 50;
const MOST_SEARCHED: u32 = 1022;

/// The network, as this computer meets it. Nothing but `log_in` sends an access code.
pub trait Network: Send + Sync {
    fn system(&self) -> System;
    /// Open a port, and close it.
    fn open(&self, host: &str, port: u16, limit_s: f64) -> Result<(), Failure>;
    /// What a system's tool prints. None when it did not run to its end, or failed without a word.
    fn run(&self, argv: &[String], limit_s: f64) -> Option<String>;
    /// This computer's own address toward `host`.
    fn own_address(&self, host: &str) -> Option<IpAddr>;
    /// Whether a Mac's own program opens the port, asked after a refusal of "no route".
    fn system_opens(&self, host: &str, port: u16) -> bool;
    /// The certificate the device there shows. None when there is none that can be read.
    fn certificate(&self, host: &str, port: u16, limit_s: f64) -> Option<Certificate>;
    /// The same of several, at once, in their order.
    fn certificates(&self, hosts: &[String], port: u16, limit_s: f64) -> Vec<Option<Certificate>>;
    /// Try an access code: a login behind the serial check, ended at once.
    fn log_in(&self, place: &Place) -> Result<(), Failure>;
    /// Whether a search may look through the network this computer has that address on: a private one
    /// alone. Beyond it are other people's computers.
    fn may_be_searched(&self, own: Ipv4Addr) -> bool {
        own.is_private()
    }
}

// -- each system's tools --------------------------------------------------------------------------

/// `{address}` in an argument or a pattern is the address asked about.
struct Row {
    ping: &'static [&'static str],
    /// The echo came. Windows' `ping` says "Reply from" of a host that cannot be reached too.
    answered: &'static str,
    ms: &'static str,
    /// The ping ran to its end, whatever came of it.
    ended: &'static str,
    neighbours: &'static [&'static str],
    /// An entry with a hardware address, `mac`, and its `standing` where the system gives one.
    neighbour: &'static str,
    /// The standings that count. An old entry outlives a printer that was turned off, so it must not read
    /// as one that answers. Where the system gives none, only an entry the ping has just renewed counts.
    counts: &'static [&'static str],
    /// The other standings known.
    counts_not: &'static [&'static str],
    /// What is in any table that was read, one without the address too.
    table: &'static str,
    network: &'static [&'static str],
    /// `address`, and the size as `prefix`, `mask` or `hexmask`.
    entry: &'static str,
    route: &'static [&'static str],
    router: &'static str,
}

const WINDOWS: Row = Row {
    ping: &["ping", "-n", "1", "-w", "2000", "{address}"],
    // The same in every language of Windows.
    answered: "TTL=",
    ms: r"(?:time|Zeit|temps|tiempo)[=<]\s*(?P<ms>\d+)\s*ms",
    ended: r"=\s*1\D+=\s*\d+\D+=\s*\d+\s*\(\d+%",
    neighbours: &["netsh", "interface", "ipv4", "show", "neighbors"],
    neighbour: r"^\s*{address}\s+(?P<mac>[0-9a-fA-F]{2}(?:-[0-9a-fA-F]{2}){5})\s+(?P<standing>\S+)",
    counts: &["Reachable", "Permanent"],
    counts_not: &["Stale", "Delay", "Probe", "Incomplete", "Unreachable"],
    table: r"(?m)^\s*\d+\.\d+\.\d+\.\d+\s",
    network: &["ipconfig"],
    entry: r"IPv4[^:\n]*:\s*(?P<address>\d+\.\d+\.\d+\.\d+)[^\n]*\n[^:\n]*:\s*(?P<mask>\d+\.\d+\.\d+\.\d+)",
    route: &["route", "print", "-4"],
    router: r"(?m)^\s*0\.0\.0\.0\s+0\.0\.0\.0\s+(?P<router>\d+\.\d+\.\d+\.\d+)",
};

const MAC: Row = Row {
    ping: &["ping", "-c", "1", "-t", "2", "{address}"],
    answered: "bytes from",
    ms: r"time=(?P<ms>[\d.]+) ms",
    ended: r"\d+ packets transmitted, \d+ (?:packets )?received",
    neighbours: &["arp", "-n", "{address}"],
    neighbour: r"\({address}\) at (?P<mac>[0-9a-fA-F]{1,2}(?::[0-9a-fA-F]{1,2}){5})",
    counts: &[],
    counts_not: &[],
    table: r"\) at |no entry",
    network: &["ifconfig"],
    entry: r"inet (?P<address>\d+\.\d+\.\d+\.\d+) netmask 0x(?P<hexmask>[0-9a-f]{8})",
    route: &["netstat", "-rn", "-f", "inet"],
    router: r"(?m)^default\s+(?P<router>\d+\.\d+\.\d+\.\d+)",
};

const LINUX: Row = Row {
    ping: &["ping", "-c", "1", "-W", "2", "{address}"],
    answered: "bytes from",
    ms: r"time=(?P<ms>[\d.]+) ms",
    ended: r"\d+ packets transmitted, \d+ (?:packets )?received",
    neighbours: &["ip", "neigh", "show", "{address}"],
    neighbour: r"^{address}\s.*lladdr (?P<mac>[0-9a-fA-F:]{17})\s(?:.*\s)?(?P<standing>\S+)\s*$",
    counts: &["REACHABLE", "PERMANENT"],
    counts_not: &["STALE", "DELAY", "PROBE", "FAILED", "INCOMPLETE", "NOARP", "NONE"],
    // It prints nothing of an address it does not hold.
    table: "",
    network: &["ip", "-o", "-4", "addr", "show"],
    entry: r"inet (?P<address>\d+\.\d+\.\d+\.\d+)/(?P<prefix>\d+)",
    route: &["ip", "route", "show", "default"],
    router: r"(?m)^default via (?P<router>\d+\.\d+\.\d+\.\d+)",
};

fn row(system: System) -> Option<&'static Row> {
    match system {
        System::Windows => Some(&WINDOWS),
        System::Mac => Some(&MAC),
        System::Linux => Some(&LINUX),
        System::Other => None,
    }
}

fn pattern(text: &str) -> Regex {
    Regex::new(text).expect("a pattern of the table")
}

fn argv(words: &[&str], address: &str) -> Vec<String> {
    words.iter().map(|word| word.replace("{address}", address)).collect()
}

// -- reading what they print ----------------------------------------------------------------------

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Ping {
    /// With the round trip in whole milliseconds, when it was read.
    Answered(Option<u64>),
    Silent,
    NotRead,
}

impl Ping {
    pub fn word(self) -> &'static str {
        match self {
            Self::Answered(_) => "answered",
            Self::Silent => "silent",
            Self::NotRead => NOT_READ,
        }
    }

    pub fn ms(self) -> Option<u64> {
        if let Self::Answered(ms) = self { ms } else { None }
    }
}

const NOT_READ: &str = "not_read";

/// What the table of neighbours holds of an address.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Neighbour {
    /// A hardware address that counts, in lower case with `:` between its bytes.
    Is(String),
    /// None that counts.
    Nobody,
    NotRead,
}

impl Neighbour {
    pub fn mac(&self) -> Option<&str> {
        if let Self::Is(mac) = self { Some(mac) } else { None }
    }
}

fn read_ping(row: &Row, output: Option<&str>) -> Ping {
    let Some(output) = output else { return Ping::NotRead };
    if pattern(row.answered).is_match(output) {
        let ms = pattern(row.ms).captures(output).and_then(|found| found["ms"].parse::<f64>().ok());
        return Ping::Answered(ms.map(|ms| ms as u64));
    }
    if pattern(row.ended).is_match(output) { Ping::Silent } else { Ping::NotRead }
}

/// `renewed`: the device has just answered, so its entry is a new one.
fn read_neighbour(row: &Row, output: Option<&str>, address: &str, renewed: bool) -> Neighbour {
    let Some(output) = output else { return Neighbour::NotRead };
    let entry = pattern(&row.neighbour.replace("{address}", &regex_lite::escape(address)));
    let mut unknown = !pattern(row.table).is_match(output);
    for found in output.lines().filter_map(|line| entry.captures(line)) {
        let Some(mac) = normal_mac(&found["mac"]) else { continue };
        let counts = match found.name("standing").map(|standing| standing.as_str()) {
            None => renewed,
            Some(standing) => {
                unknown |= !row.counts.contains(&standing) && !row.counts_not.contains(&standing);
                row.counts.contains(&standing)
            }
        };
        if counts {
            return Neighbour::Is(mac);
        }
    }
    if unknown { Neighbour::NotRead } else { Neighbour::Nobody }
}

/// How many bits of `own` name its network.
fn read_prefix(row: &Row, output: Option<&str>, own: Ipv4Addr) -> Option<u32> {
    let of_own = |found: &Captures| found["address"].parse() == Ok(own);
    let found = pattern(row.entry).captures_iter(output?).find(of_own)?;
    if let Some(prefix) = found.name("prefix") {
        return prefix.as_str().parse().ok().filter(|prefix| *prefix <= 32);
    }
    let mask = match found.name("hexmask") {
        Some(mask) => u32::from_str_radix(mask.as_str(), 16).ok()?,
        None => found["mask"].parse::<Ipv4Addr>().ok()?.into(),
    };
    (mask.leading_ones() == mask.count_ones()).then(|| mask.count_ones())
}

fn read_router(row: &Row, output: Option<&str>) -> Option<String> {
    pattern(row.router).captures(output?).map(|found| found["router"].to_owned())
}

/// None for what is no hardware address, and for the two that name nobody.
fn normal_mac(text: &str) -> Option<String> {
    let bytes: Option<Vec<u8>> =
        text.split([':', '-']).map(|byte| u8::from_str_radix(byte, 16).ok()).collect();
    let bytes = bytes.filter(|bytes| bytes.len() == 6)?;
    if bytes.iter().all(|byte| *byte == 0) || bytes.iter().all(|byte| *byte == 0xff) {
        return None;
    }
    Some(bytes.iter().map(|byte| format!("{byte:02x}")).collect::<Vec<_>>().join(":"))
}

/// A hardware address as a report holds it: enough to tell two apart, and no way back to it.
pub fn digest(connector_id: &str, mac: Option<&str>) -> Option<String> {
    let of = Sha256::digest(format!("{connector_id} {}", mac?.to_lowercase()));
    Some(of.iter().take(6).map(|byte| format!("{byte:02x}")).collect())
}

/// An address as it leaves this computer (contracts/connector-relay.md, "Addresses in what travels"): a
/// private one and a host name as they are, any other as `public`.
pub fn travelling(address: &str) -> &str {
    let private = match address.split('%').next().unwrap_or_default().parse() {
        Ok(IpAddr::V4(own)) => own.is_private() || own.is_link_local() || own.is_loopback(),
        Ok(IpAddr::V6(own)) => own.is_unique_local() || own.is_unicast_link_local() || own.is_loopback(),
        Err(_) => true,
    };
    if private { address } else { "public" }
}

/// The network of `address`: its first address and its size.
fn network_of(address: Option<&str>, prefix: Option<u32>) -> Option<(u32, u32)> {
    let (address, prefix) = (address?.parse::<Ipv4Addr>().ok()?, prefix.filter(|prefix| *prefix <= 32)?);
    let mask = u32::MAX.checked_shl(32 - prefix).unwrap_or(0);
    Some((u32::from(address) & mask, prefix))
}

// -- one look ---------------------------------------------------------------------------------------

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum PortSeen {
    Open,
    Refused,
    Silent,
    NoRoute,
    /// The printer has no such port: a Prusa has no file port.
    HasNone,
    NotRead,
}

impl PortSeen {
    pub fn word(self) -> &'static str {
        match self {
            Self::Open => "open",
            Self::Refused => "refused",
            Self::Silent => "silent",
            Self::NoRoute => "no_route",
            Self::HasNone | Self::NotRead => NOT_READ,
        }
    }

    fn of(tried: &Result<(), Failure>) -> Self {
        match tried.as_ref().map_err(Failure::reason) {
            Ok(()) => Self::Open,
            Err(ConnectReason::Refused) => Self::Refused,
            Err(ConnectReason::Timeout) => Self::Silent,
            Err(ConnectReason::NoRoute) => Self::NoRoute,
            // This computer had no network, or did not allow it, for example: nothing about the printer.
            Err(_) => Self::NotRead,
        }
    }
}

fn since_ms(clock: &dyn Clock, began: f64) -> u64 {
    ((clock.now() - began) * 1000.0).round_ties_even().max(0.0) as u64
}

fn try_port(
    network: &dyn Network,
    clock: &dyn Clock,
    host: &str,
    port: u16,
    limit_s: f64,
) -> (PortSeen, u64) {
    let began = clock.now();
    let seen = PortSeen::of(&network.open(host, port, limit_s));
    (seen, since_ms(clock, began))
}

/// What this computer sees of its network at one moment.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Facts {
    /// Its own address toward the printer, and the size of its network.
    pub address: Option<String>,
    pub prefix: Option<u32>,
    pub router: Neighbour,
    /// Read only for a printer on this computer's own network.
    pub printer: Neighbour,
    pub ping: Ping,
}

/// How the printer is known to be there while the facts are read.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Printer {
    /// It has just answered, so it is not pinged.
    HasAnswered,
    IsPinged,
}

pub fn facts(network: &dyn Network, host: &str, printer: Printer) -> Facts {
    let address = network.own_address(host);
    let mut facts = Facts {
        address: address.map(|own| own.to_string()),
        prefix: None,
        router: Neighbour::NotRead,
        printer: Neighbour::NotRead,
        ping: Ping::NotRead,
    };
    let Some(row) = row(network.system()) else { return facts };
    let run = |words, of: &str| network.run(&argv(words, of), TOOL_LIMIT_S);
    if printer == Printer::IsPinged {
        let output = network.run(&argv(row.ping, host), PING_LIMIT_S + 1.0);
        facts.ping = read_ping(row, output.as_deref());
    }
    let output = run(row.network, host);
    if let Some(IpAddr::V4(own)) = address {
        facts.prefix = read_prefix(row, output.as_deref(), own);
    }
    if let Some(router) = read_router(row, run(row.route, host).as_deref()) {
        facts.router = read_neighbour(row, run(row.neighbours, &router).as_deref(), &router, true);
    }
    let own_network = network_of(facts.address.as_deref(), facts.prefix);
    if own_network.is_some() && network_of(Some(host), facts.prefix) == own_network {
        let renewed = printer == Printer::HasAnswered || matches!(facts.ping, Ping::Answered(_));
        facts.printer = read_neighbour(row, run(row.neighbours, host).as_deref(), host, renewed);
    }
    facts
}

// -- the probe --------------------------------------------------------------------------------------

/// Which device answers at the printer's address, by its hardware address.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Device {
    Printer,
    Other,
    Nobody,
    NotRead,
}

impl Device {
    pub fn word(self) -> &'static str {
        match self {
            Self::Printer => "printer",
            Self::Other => "other",
            Self::Nobody => "none",
            Self::NotRead => NOT_READ,
        }
    }
}

/// What one probe saw, `now`, beside what the last connection had, `then`.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Probe {
    pub status_port: PortSeen,
    pub status_port_ms: u64,
    pub file_port: PortSeen,
    pub file_port_ms: u64,
    pub ping: Ping,
    pub device: Device,
    pub device_mac_now: Option<String>,
    pub device_mac_then: Option<String>,
    pub address_now: Option<String>,
    pub address_then: Option<String>,
    pub prefix_now: Option<u32>,
    /// None when one of the two was not read.
    pub same_network: Option<bool>,
    pub same_router: Option<bool>,
    pub router_mac_now: Option<String>,
    pub router_mac_then: Option<String>,
    /// A Mac keeps the connector from the printer. None when it was not asked.
    pub blocked: Option<bool>,
    /// The end of another serial number that the device's certificate names.
    pub other_serial_end: Option<String>,
}

/// What a probe rests on.
pub struct Asked<'a> {
    pub place: &'a Place,
    pub then: Option<&'a LastConnection>,
    /// Of the last try to connect: why it failed, and the whole seconds it took.
    pub reason: Option<ConnectReason>,
    pub took_s: Option<u64>,
    pub port_limit_s: f64,
}

pub fn probe(network: &dyn Network, clock: &dyn Clock, asked: &Asked) -> Probe {
    let (host, ports, limit_s) = (&*asked.place.host, asked.place.ports, asked.port_limit_s);
    let (status_port, status_port_ms) = try_port(network, clock, host, ports.status(), limit_s);
    let (file_port, file_port_ms) = if asked.place.is_prusa() {
        (PortSeen::HasNone, 0)
    } else {
        try_port(network, clock, host, ports.file(), limit_s)
    };
    let mut other_serial_end = None;
    if asked.place.is_prusa() {
        // A Prusa shows no certificate: PrusaLink tells the serial number, once it takes the password.
        if status_port == PortSeen::Open
            && let Err(Failure::OtherPrusa(end)) = network.log_in(asked.place)
        {
            other_serial_end = Some(end);
        }
    } else if status_port == PortSeen::Open
        && !asked.place.serial.is_empty()
        && let Some(found) = network.certificate(host, ports.status(), limit_s)
        && !found.common_name.is_empty()
        && !found.names(&asked.place.serial)
    {
        other_serial_end = Some(found.serial_end());
    }
    let facts = facts(network, host, Printer::IsPinged);
    let then = asked.then;
    let router_then = then.and_then(|then| then.router_mac.clone());
    let device_then = then.and_then(|then| then.printer_mac.clone());
    let device = match (&facts.printer, &device_then) {
        (Neighbour::NotRead, _) | (_, None) => Device::NotRead,
        (Neighbour::Nobody, _) => Device::Nobody,
        (Neighbour::Is(now), Some(then)) if now == then => Device::Printer,
        _ => Device::Other,
    };
    let now = network_of(facts.address.as_deref(), facts.prefix);
    let before = then.and_then(|then| network_of(then.address.as_deref(), then.prefix?.try_into().ok()));
    // Asked only after a "no route" that came at once: one that took its time is the network's.
    let blocked = (network.system() == System::Mac && asked.reason == Some(ConnectReason::NoRoute))
        .then(|| asked.took_s == Some(0) && network.system_opens(host, ports.status()));
    Probe {
        status_port,
        status_port_ms,
        file_port,
        file_port_ms,
        ping: facts.ping,
        device,
        device_mac_now: facts.printer.mac().map(str::to_owned),
        device_mac_then: device_then,
        address_now: facts.address,
        address_then: then.and_then(|then| then.address.clone()),
        prefix_now: facts.prefix,
        same_network: now.zip(before).map(|(now, before)| now == before),
        same_router: facts.router.mac().zip(router_then.as_deref()).map(|(now, then)| now == then),
        router_mac_now: facts.router.mac().map(str::to_owned),
        router_mac_then: router_then,
        blocked,
        other_serial_end,
    }
}

// -- the search -------------------------------------------------------------------------------------

/// What a search found of one printer.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Search {
    /// How many addresses were to be looked at.
    pub addresses: usize,
    pub found: Option<String>,
    /// The devices that show a serial number nobody searched for: their address, and its end.
    pub others: Vec<(String, String)>,
    pub took_ms: u64,
}

/// Every address of this computer's network, its own among them. Empty when the network was not read, is
/// not a private one, or is larger than is searched.
pub fn to_search(network: &dyn Network, own: Option<&str>, prefix: Option<u32>) -> Vec<String> {
    let Some((first, prefix)) = network_of(own, prefix) else { return Vec::new() };
    let last = first | u32::MAX.checked_shr(prefix).unwrap_or(0);
    // The first names the network and the last is everyone's, but in the two smallest.
    let (first, last) = if prefix >= 31 { (first, last) } else { (first + 1, last - 1) };
    let private = own.and_then(|own| own.parse().ok()).is_some_and(|own| network.may_be_searched(own));
    if !private || last - first >= MOST_SEARCHED {
        return Vec::new();
    }
    (first..=last).map(|address| Ipv4Addr::from(address).to_string()).collect()
}

/// One pass of `addresses` for several printers, a `Search` for each of `serials`. A certificate is
/// read at each address and nothing else is sent. It ends once all are found.
pub fn search(
    network: &dyn Network,
    clock: &dyn Clock,
    addresses: &[String],
    serials: &[String],
    port: u16,
    limit_s: f64,
) -> Vec<Search> {
    let began = clock.now();
    let mut results = vec![Search { addresses: addresses.len(), ..Search::default() }; serials.len()];
    for batch in addresses.chunks(SEARCH_AT_ONCE) {
        for (address, found) in batch.iter().zip(network.certificates(batch, port, limit_s)) {
            let Some(found) = found else { continue };
            let mut stranger = !found.common_name.is_empty();
            for (result, serial) in results.iter_mut().zip(serials) {
                if found.names(serial) {
                    stranger = false;
                    result.found.get_or_insert_with(|| address.clone());
                }
            }
            if stranger {
                results.iter_mut().for_each(|one| one.others.push((address.clone(), found.serial_end())));
            }
        }
        if results.iter().all(|result| result.found.is_some()) {
            break;
        }
    }
    let took_ms = since_ms(clock, began);
    results.iter_mut().for_each(|result| result.took_ms = took_ms);
    results
}

#[cfg(test)]
mod tests;
