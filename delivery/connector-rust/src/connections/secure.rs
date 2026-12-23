//! The secure connections, and the only file that names the TLS library. Which ciphers and versions
//! of TLS a printer is offered is decided here.
//!
//! SEEN of an H2S: TLS 1.3 on the status port, 1.2 on the file port. Which cipher the file port
//! takes is not known. Under TLS 1.2 this library offers only those that agree on a new key for
//! each connection (ECDHE) with GCM or ChaCha20; a printer with none of them cannot be connected to
//! until this file uses another library.

use std::io::{self, Read, Write};
use std::net::{Shutdown, TcpStream};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError};

use rustls::client::danger::{HandshakeSignatureValid, ServerCertVerified, ServerCertVerifier};
use rustls::crypto::CryptoProvider;
use rustls::crypto::ring::{self, kx_group};
use rustls::pki_types::{CertificateDer, IpAddr, Ipv4Addr, ServerName, UnixTime};
use rustls::{
    CertificateError, ClientConfig, ClientConnection, DigitallySignedStruct, Error, PeerMisbehaved,
    ProtocolVersion, SignatureScheme,
};

use super::certificate::{self, Certificate};
use super::{Failure, Left, each, one_line, reach, within};
use crate::ports::SecureForm;

/// A certificate's names prove nothing here: `Tls::secure` looks at them. What is held is that the
/// device has the certificate's key, without which anyone could show a printer's certificate.
#[derive(Debug)]
struct HoldsItsKey(Arc<CryptoProvider>);

impl HoldsItsKey {
    /// By our own reading of the key: the library's refuses a certificate of X.509 version 1.
    fn signed(
        &self,
        message: &[u8],
        certificate: &CertificateDer,
        signed: &DigitallySignedStruct,
    ) -> Result<HandshakeSignatureValid, Error> {
        let (_, key) =
            certificate::read(certificate).ok_or(Error::InvalidCertificate(CertificateError::BadEncoding))?;
        let known = self.0.signature_verification_algorithms.mapping;
        let (_, ways) = known
            .iter()
            .find(|(scheme, _)| *scheme == signed.scheme)
            .ok_or(PeerMisbehaved::SignedHandshakeWithUnadvertisedSigScheme)?;
        let fits = |way: &&&dyn rustls::pki_types::SignatureVerificationAlgorithm| {
            way.public_key_alg_id().as_ref() == key.algorithm
                && way.verify_signature(key.key, message, signed.signature()).is_ok()
        };
        match ways.iter().find(fits) {
            Some(_) => Ok(HandshakeSignatureValid::assertion()),
            None => Err(Error::InvalidCertificate(CertificateError::BadSignature)),
        }
    }
}

impl ServerCertVerifier for HoldsItsKey {
    fn verify_server_cert(
        &self,
        _: &CertificateDer,
        _: &[CertificateDer],
        _: &ServerName,
        _: &[u8],
        _: UnixTime,
    ) -> Result<ServerCertVerified, Error> {
        Ok(ServerCertVerified::assertion())
    }

    fn verify_tls12_signature(
        &self,
        message: &[u8],
        certificate: &CertificateDer,
        signed: &DigitallySignedStruct,
    ) -> Result<HandshakeSignatureValid, Error> {
        self.signed(message, certificate, signed)
    }

    fn verify_tls13_signature(
        &self,
        message: &[u8],
        certificate: &CertificateDer,
        signed: &DigitallySignedStruct,
    ) -> Result<HandshakeSignatureValid, Error> {
        self.signed(message, certificate, signed)
    }

    fn supported_verify_schemes(&self) -> Vec<SignatureScheme> {
        self.0.signature_verification_algorithms.supported_schemes()
    }
}

/// Makes connections that resume each other's TLS session: a file port's data connection resumes
/// its control connection's, as printers demand. So there is one for each visit to a printer.
#[derive(Clone)]
pub struct Tls(Arc<ClientConfig>);

impl Default for Tls {
    fn default() -> Self {
        // Marked deprecated only for lacking post-quantum key exchange, which no printer is known to
        // have.
        #[allow(deprecated)]
        let mut provider = ring::default_provider();
        // The order in which the Python connector offers them to a printer.
        provider.kx_groups = vec![kx_group::X25519, kx_group::SECP256R1, kx_group::SECP384R1];
        let provider = Arc::new(provider);
        let config = ClientConfig::builder_with_provider(provider.clone())
            .with_protocol_versions(&[&rustls::version::TLS13, &rustls::version::TLS12])
            .expect("the library's own ciphers fit its own versions")
            .dangerous()
            .with_custom_certificate_verifier(Arc::new(HoldsItsKey(provider)))
            .with_no_client_auth();
        Self(Arc::new(config))
    }
}

impl Tls {
    /// Make `tcp` secure, and hand it back only when the device's certificate names `serial`. Any
    /// other device is sent nothing after the handshake.
    pub fn secure(&self, tcp: TcpStream, host: &str, serial: &str, left: Left) -> Result<Secure, Failure> {
        let (tls, tcp, certificate) = self.handshake(tcp, host, left)?;
        let certificate = match certificate {
            Some(own) if own.names(serial) => own,
            other => {
                let _ = tcp.shutdown(Shutdown::Both);
                return Err(Failure::OtherSerial(other.map(|own| own.serial_end()).unwrap_or_default()));
            }
        };
        let form = SecureForm {
            tls_version: tls.protocol_version().map(|version| match version {
                ProtocolVersion::TLSv1_2 => "TLSv1.2".into(),
                ProtocolVersion::TLSv1_3 => "TLSv1.3".into(),
                other => format!("{other:?}"),
            }),
            cipher: tls.negotiated_cipher_suite().map(|suite| usual_name(&format!("{:?}", suite.suite()))),
            certificate_version: certificate.version,
            key_type: certificate.key_type.clone(),
        };
        let mut state = State { tls, came: Vec::new(), ended: false, broken: false };
        // A device may speak at once, and its first words come with the end of the handshake.
        if std::env::var_os("PENGUIN_PROBE").is_some() {
            let early = state.tls.process_new_packets().map_err(io::Error::other)?;
            eprintln!("early {}", early.plaintext_bytes_to_read());
        }
        if std::env::var_os("PENGUIN_PROBE_OLD").is_none() {
            state.unpack()?;
        }
        Ok(Secure { tcp, over: AtomicBool::new(false), state: Mutex::new(state), certificate, form })
    }

    /// The certificate is None when it cannot be read.
    fn handshake(
        &self,
        mut tcp: TcpStream,
        host: &str,
        left: Left,
    ) -> Result<(ClientConnection, TcpStream, Option<Certificate>), Failure> {
        // An address is named to nobody, so any stands for one the library cannot read.
        let nowhere = ServerName::IpAddress(IpAddr::V4(Ipv4Addr::from([0, 0, 0, 0])));
        let name = ServerName::try_from(host.to_owned()).unwrap_or(nowhere);
        let mut tls = ClientConnection::new(self.0.clone(), name).map_err(tls_failure)?;
        while tls.is_handshaking() {
            flush(&mut tls, &tcp, left)?;
            if !tls.is_handshaking() {
                break;
            }
            until_readable(&tcp, Some(left), &AtomicBool::new(false))?;
            if tls.read_tls(&mut tcp).map_err(in_time)? == 0 {
                return Err(Failure::Tls("the device ended the connection before it was secure".into()));
            }
            if let Err(error) = tls.process_new_packets() {
                // The device is told why, if it still listens.
                let _ = flush(&mut tls, &tcp, left);
                return Err(tls_failure(error));
            }
        }
        flush(&mut tls, &tcp, left)?;
        let shown = tls.peer_certificates().and_then(|all| all.first());
        let certificate = shown.and_then(|der| certificate::read(der)).map(|(own, _)| own);
        Ok((tls, tcp, certificate))
    }
}

fn tls_failure(error: Error) -> Failure {
    Failure::Tls(one_line(error))
}

/// OpenSSL's name for a cipher, which the Python connector reports: the one to compare by.
fn usual_name(name: &str) -> String {
    match name.strip_prefix("TLS13_") {
        Some(rest) => format!("TLS_{rest}"),
        None => name
            .trim_start_matches("TLS_")
            .replace("_WITH_", "_")
            .replace("AES_", "AES")
            .replace("_POLY1305_SHA256", "_POLY1305")
            .replace('_', "-"),
    }
}

/// Send what the library has made ready.
fn flush(tls: &mut ClientConnection, mut tcp: &TcpStream, left: Left) -> io::Result<()> {
    while tls.wants_write() {
        tcp.set_write_timeout(Some(left()?))?;
        if tls.write_tls(&mut tcp).map_err(in_time)? == 0 {
            return Err(io::ErrorKind::WriteZero.into());
        }
    }
    Ok(())
}

/// Have the next read of `tcp` wait no longer than `left` says, or until `over`.
#[cfg(not(windows))]
fn until_readable(tcp: &TcpStream, left: Option<Left>, _over: &AtomicBool) -> io::Result<()> {
    // `over` comes with a `shutdown`, which ends a read that waits.
    tcp.set_read_timeout(left.map(|left| left()).transpose()?)
}

/// Wait until `tcp` has something to read, as long as `left` says, or until `over`. On Windows a
/// `shutdown` does not end a read that waits (SEEN), so no read is begun before there is
/// something for it, and the wait looks up now and then.
#[cfg(windows)]
fn until_readable(tcp: &TcpStream, left: Option<Left>, over: &AtomicBool) -> io::Result<()> {
    use std::os::windows::io::AsRawSocket;
    use std::time::{Duration, Instant};
    use windows_sys::Win32::Networking::WinSock::{POLLRDNORM, WSAPOLLFD, WSAPoll};
    const LOOK: Duration = Duration::from_millis(100);
    if std::env::var_os("PENGUIN_PROBE_OLD").is_some() {
        return tcp.set_read_timeout(left.map(|left| left()).transpose()?);
    }
    let end = left.map(|left| left()).transpose()?.map(|left| Instant::now() + left);
    loop {
        if over.load(Ordering::SeqCst) {
            return Err(io::Error::new(io::ErrorKind::NotConnected, "the connection was ended"));
        }
        // Asked again, since it may say that the wait is to end.
        left.map(|left| left()).transpose()?;
        let wait = end.map_or(LOOK, |end| end.saturating_duration_since(Instant::now()).min(LOOK));
        if wait.is_zero() {
            return Err(io::ErrorKind::TimedOut.into());
        }
        let mut asked = WSAPOLLFD { fd: tcp.as_raw_socket() as _, events: POLLRDNORM, revents: 0 };
        // At least a thousandth, or the last of the wait would be no wait.
        match unsafe { WSAPoll(&mut asked, 1, wait.as_millis().max(1) as i32) } {
            0 => {}
            // Something to read, the end, or an error that the read will tell.
            1.. => return Ok(()),
            _ => return Err(io::Error::last_os_error()),
        }
    }
}

/// An error of the system's, with one word for a wait that was too long, whatever this system
/// calls it.
fn in_time(error: io::Error) -> io::Error {
    match error.kind() {
        io::ErrorKind::WouldBlock | io::ErrorKind::TimedOut => {
            io::Error::new(io::ErrorKind::TimedOut, "timed out")
        }
        _ => error,
    }
}

/// The certificate the device at `host` shows, and nothing sent to it but the handshake. For
/// looking at the network.
pub fn read_certificate(host: &str, port: u16, limit_s: f64) -> Result<Certificate, Failure> {
    let left = within(limit_s);
    let tcp = reach(host, port, &left)?;
    let (_, tcp, certificate) = Tls::default().handshake(tcp, host, &left)?;
    let _ = tcp.shutdown(Shutdown::Both);
    certificate.ok_or_else(|| Failure::Tls("the device's certificate cannot be read".into()))
}

/// A secure connection to a device whose certificate names the printer's serial number. One
/// thread reads, and any may send meanwhile.
pub struct Secure {
    tcp: TcpStream,
    /// Ended by `end`.
    over: AtomicBool,
    state: Mutex<State>,
    certificate: Certificate,
    form: SecureForm,
}

struct State {
    tls: ClientConnection,
    /// Arrived and not yet read.
    came: Vec<u8>,
    /// The device has said goodbye.
    ended: bool,
    /// Nothing more is sent: a part of something may have gone, and the rest must not follow.
    broken: bool,
}

/// What did not go.
#[derive(Debug)]
pub enum Unsent {
    /// Certainly none of it.
    Nothing,
    /// Some or all of it may have gone, or may yet.
    Perhaps(io::Error),
}

impl From<Unsent> for io::Error {
    fn from(unsent: Unsent) -> Self {
        match unsent {
            Unsent::Nothing => io::Error::new(io::ErrorKind::NotConnected, "the connection has ended"),
            Unsent::Perhaps(error) => error,
        }
    }
}

impl Secure {
    pub fn certificate(&self) -> &Certificate {
        &self.certificate
    }

    pub fn form(&self) -> &SecureForm {
        &self.form
    }

    fn state(&self) -> MutexGuard<'_, State> {
        self.state.lock().unwrap_or_else(PoisonError::into_inner)
    }

    /// Send `data`. After a failure the connection is over, so that no part of it goes later.
    pub fn send(&self, data: &[u8], left: Left) -> Result<(), Unsent> {
        let mut state = self.state();
        if state.broken {
            return Err(Unsent::Nothing);
        }
        let mut rest = data;
        while !rest.is_empty() {
            let sent = state.tls.writer().write(rest).and_then(|count| {
                rest = &rest[count..];
                flush(&mut state.tls, &self.tcp, left)
            });
            if let Err(error) = sent {
                state.broken = true;
                let _ = self.tcp.shutdown(Shutdown::Both);
                return Err(Unsent::Perhaps(error));
            }
        }
        Ok(())
    }

    /// The next bytes that arrive, none at the connection's end. `left` limits each wait. None
    /// waits for as long as it takes, until `end`. An end without a goodbye is an error
    /// (`UnexpectedEof`).
    pub fn receive(&self, left: Option<Left>) -> io::Result<Vec<u8>> {
        let mut arrived = [0; 16 * 1024];
        loop {
            {
                let mut state = self.state();
                if !state.came.is_empty() {
                    return Ok(std::mem::take(&mut state.came));
                }
                if state.ended {
                    return Ok(Vec::new());
                }
            }
            // Waited for with nothing held, so that others can send.
            until_readable(&self.tcp, left, &self.over).map_err(in_time)?;
            let count = match (&self.tcp).read(&mut arrived) {
                Err(error) if error.kind() == io::ErrorKind::Interrupted => continue,
                other => other.map_err(in_time)?,
            };
            if count == 0 {
                return Err(io::Error::new(io::ErrorKind::UnexpectedEof, "the connection dropped"));
            }
            self.state().take(&arrived[..count])?;
            self.answer()?;
        }
    }

    /// What the library itself has to say, a new key for one.
    fn answer(&self) -> io::Result<()> {
        let mut state = self.state();
        if state.broken {
            return Ok(());
        }
        flush(&mut state.tls, &self.tcp, &each(crate::printer_values::PUBLISH_LIMIT_S)).inspect_err(|_| {
            state.broken = true;
            let _ = self.tcp.shutdown(Shutdown::Both);
        })
    }

    /// Say goodbye, as TLS does, and wait for the device's own. Without it the end of a file can
    /// be lost.
    pub fn goodbye(&self, left: Left) -> io::Result<()> {
        {
            let mut state = self.state();
            if state.broken {
                return Err(Unsent::Nothing.into());
            }
            state.tls.send_close_notify();
            state.broken = true;
            flush(&mut state.tls, &self.tcp, left)?;
        }
        while !self.receive(Some(left))?.is_empty() {}
        Ok(())
    }

    /// End the connection now, from any thread. Whoever reads or sends stops.
    pub fn end(&self) {
        self.over.store(true, Ordering::SeqCst);
        // Before the state, since one who sends may be waiting with the state in hand.
        let _ = self.tcp.shutdown(Shutdown::Both);
        self.state().broken = true;
    }
}

impl Drop for Secure {
    fn drop(&mut self) {
        let _ = self.tcp.shutdown(Shutdown::Both);
    }
}

impl State {
    /// Take in what arrived from the network.
    fn take(&mut self, mut arrived: &[u8]) -> io::Result<()> {
        while !arrived.is_empty() && !self.ended {
            self.tls.read_tls(&mut arrived)?;
            self.unpack()?;
        }
        Ok(())
    }

    /// Take what the library has made readable.
    fn unpack(&mut self) -> io::Result<()> {
        let told = self.tls.process_new_packets().map_err(io::Error::other)?;
        let start = self.came.len();
        self.came.resize(start + told.plaintext_bytes_to_read(), 0);
        self.tls.reader().read_exact(&mut self.came[start..])?;
        self.ended = told.peer_has_closed();
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use std::io::ErrorKind;
    use std::net::TcpListener;
    use std::sync::mpsc::{Sender, channel};
    use std::thread::JoinHandle;

    use rustls::pki_types::{PrivateKeyDer, PrivatePkcs8KeyDer};
    use rustls::server::{ClientHello, ResolvesServerCert};
    use rustls::sign::{CertifiedKey, SigningKey};
    use rustls::{ServerConfig, ServerConnection, Stream};

    use super::*;

    /// A made-up key: Ed25519, all of whose bytes are `byte`.
    fn key(byte: u8) -> Arc<dyn SigningKey> {
        let head = b"\x30\x2e\x02\x01\x00\x30\x05\x06\x03\x2b\x65\x70\x04\x22\x04\x20";
        let key = PrivateKeyDer::Pkcs8(PrivatePkcs8KeyDer::from([&head[..], &[byte; 32]].concat()));
        ring::sign::any_supported_type(&key).expect("a key")
    }

    fn der(tag: u8, parts: &[&[u8]]) -> Vec<u8> {
        let content = parts.concat();
        [&[tag, u8::try_from(content.len()).expect("short")][..], &content].concat()
    }

    /// A certificate of X.509 version 1 that names `S1` and holds the public half of `key`.
    fn certificate_of(key: &dyn SigningKey) -> CertificateDer<'static> {
        let algorithm = der(0x30, &[b"\x06\x03\x2b\x65\x70"]);
        let name = der(0x30, &[&der(0x31, &[&der(0x30, &[b"\x06\x03\x55\x04\x03", &der(0x0c, &[b"S1"])])])]);
        let public = key.public_key().expect("its public half");
        let signed =
            der(0x30, &[b"\x02\x01\x01", &algorithm, &name, &der(0x30, &[]), &name, public.as_ref()]);
        der(0x30, &[&signed, &algorithm, &der(0x03, &[b"\x00"])]).into()
    }

    #[derive(Debug)]
    struct Shows(Arc<CertifiedKey>);

    impl ResolvesServerCert for Shows {
        fn resolve(&self, _: ClientHello) -> Option<Arc<CertifiedKey>> {
            Some(self.0.clone())
        }
    }

    /// The listener and the settings of a device that shows `shown`'s certificate and signs with
    /// `own`.
    fn listening(shown: u8, own: u8, version: usize) -> (TcpListener, Arc<ServerConfig>) {
        let provider = Arc::new(CryptoProvider {
            cipher_suites: ring::ALL_CIPHER_SUITES.to_vec(),
            kx_groups: vec![kx_group::X25519],
            ..Tls::default().0.crypto_provider().as_ref().clone()
        });
        let versions = [&rustls::version::TLS12, &rustls::version::TLS13];
        let shows = CertifiedKey::new(vec![certificate_of(&*key(shown))], key(own));
        let config = ServerConfig::builder_with_provider(provider)
            .with_protocol_versions(&[versions[version]])
            .unwrap()
            .with_no_client_auth()
            .with_cert_resolver(Arc::new(Shows(Arc::new(shows))));
        (TcpListener::bind("127.0.0.1:0").unwrap(), Arc::new(config))
    }

    /// Such a device on loopback. It hands over what it receives, up to the end, once `go` lets it
    /// read.
    fn device(shown: u8, own: u8, version: usize) -> (u16, JoinHandle<Vec<u8>>, Sender<()>) {
        let (listener, config) = listening(shown, own, version);
        let port = listener.local_addr().unwrap().port();
        let (go, wait) = channel();
        let serving = std::thread::spawn(move || {
            let (mut tcp, _) = listener.accept().unwrap();
            let mut tls = ServerConnection::new(config).unwrap();
            while tls.is_handshaking() {
                if tls.complete_io(&mut tcp).is_err() {
                    return Vec::new();
                }
            }
            let _ = wait.recv();
            let mut received = Vec::new();
            let _ = Stream::new(&mut tls, &mut tcp).read_to_end(&mut received);
            received
        });
        (port, serving, go)
    }

    fn secured(port: u16, serial: &str) -> Result<Secure, Failure> {
        let left = within(60.0);
        Tls::default().secure(reach("127.0.0.1", port, &left)?, "127.0.0.1", serial, &left)
    }

    #[test]
    fn a_device_must_hold_the_key_of_the_certificate_it_shows() {
        for version in [0, 1] {
            let (port, serving, go) = device(1, 1, version);
            let secure = secured(port, "S1").expect("the printer");
            secure.send(b"the login", &within(60.0)).unwrap();
            drop(go);
            // An end without a goodbye may take from the device what it has not read yet: Windows
            // throws it away.
            let _ = secure.goodbye(&within(60.0));
            assert_eq!(serving.join().unwrap(), b"the login");
            // Another's certificate, which anyone who once asked the printer has.
            let (port, serving, go) = device(1, 2, version);
            let failure = secured(port, "S1").map(drop).unwrap_err();
            assert!(matches!(failure, Failure::Tls(_)), "{failure:?}");
            drop(go);
            assert_eq!(serving.join().unwrap(), b"");
        }
    }

    #[test]
    fn what_a_device_does_not_take_in_time_is_in_doubt_and_nothing_follows_it() {
        let (port, serving, go) = device(1, 1, 1);
        let secure = secured(port, "S1").expect("the printer");
        // More than the system holds for a device that reads nothing.
        let sent = secure.send(&vec![0; 64 << 20], &within(0.05));
        assert!(matches!(&sent, Err(Unsent::Perhaps(error)) if error.kind() != ErrorKind::NotConnected));
        assert!(matches!(secure.send(b"later", &within(60.0)), Err(Unsent::Nothing)));
        drop(go);
        assert!(!serving.join().unwrap().ends_with(b"later"));
    }

    #[test]
    fn a_cipher_has_the_name_the_python_connector_gives_it() {
        let names: Vec<_> =
            ring::ALL_CIPHER_SUITES.iter().map(|suite| usual_name(&format!("{:?}", suite.suite()))).collect();
        assert_eq!(
            names,
            [
                "TLS_AES_256_GCM_SHA384",
                "TLS_AES_128_GCM_SHA256",
                "TLS_CHACHA20_POLY1305_SHA256",
                "ECDHE-ECDSA-AES256-GCM-SHA384",
                "ECDHE-ECDSA-AES128-GCM-SHA256",
                "ECDHE-ECDSA-CHACHA20-POLY1305",
                "ECDHE-RSA-AES256-GCM-SHA384",
                "ECDHE-RSA-AES128-GCM-SHA256",
                "ECDHE-RSA-CHACHA20-POLY1305",
            ]
        );
    }

    /// Seen on a Mac: a printer of TLS 1.2 speaks last in the handshake, so its greeting can come
    /// in the same packet as the handshake's end.
    #[test]
    fn what_comes_with_the_end_of_the_handshake_is_received() {
        let (listener, config) = listening(1, 1, 0);
        let port = listener.local_addr().unwrap().port();
        let serving = std::thread::spawn(move || {
            let (mut tcp, _) = listener.accept().unwrap();
            let mut tls = ServerConnection::new(config).unwrap();
            while tls.is_handshaking() {
                while tls.wants_write() {
                    tls.write_tls(&mut tcp).unwrap();
                }
                tls.read_tls(&mut tcp).unwrap();
                tls.process_new_packets().unwrap();
            }
            tls.writer().write_all(b"220 ready").unwrap();
            tls.send_close_notify();
            let mut together = Vec::new();
            while tls.wants_write() {
                tls.write_tls(&mut together).unwrap();
            }
            tcp.write_all(&together).unwrap();
            // Until the other end has read it.
            let _ = tcp.read(&mut [0]);
        });
        let secure = secured(port, "S1").expect("the printer");
        assert_eq!(secure.receive(Some(&within(5.0))).unwrap(), b"220 ready");
        assert_eq!(secure.receive(Some(&within(5.0))).unwrap(), b"");
        drop(secure);
        serving.join().unwrap();
    }

    /// A device that takes no notice of the end, as one whose plug was pulled.
    #[test]
    fn the_end_wakes_whoever_waits_for_a_device_that_says_nothing() {
        let (port, serving, go) = device(1, 1, 1);
        let secure = Arc::new(secured(port, "S1").expect("the printer"));
        let (waiting, (tell, told)) = (secure.clone(), channel());
        std::thread::spawn(move || tell.send(waiting.receive(None).is_err()));
        // Time for the wait to begin. It ends either way.
        std::thread::sleep(std::time::Duration::from_millis(50));
        secure.end();
        // A hang guard.
        assert_eq!(told.recv_timeout(std::time::Duration::from_secs(60)), Ok(true));
        drop(go);
        serving.join().unwrap();
    }
}
