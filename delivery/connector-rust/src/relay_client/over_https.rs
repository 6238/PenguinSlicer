//! `ports::Http` of the released program, over the library `ureq`: http or https, as the address
//! says, with the certificates the computer trusts and its proxy settings.

use std::io::{self, Read};
use std::time::Duration;

use ureq::http;
use ureq::{Agent, AsSendBody, Error, Timeout};

use crate::limits::limit;
use crate::ports::{Answer, Body, Http, NoAnswer, Request};
use crate::update;

/// The most bytes of a piece of a body.
const PIECE: usize = 64 * 1024;

pub struct Https {
    /// With no slash at its end.
    address: String,
    agent: Agent,
}

impl Https {
    /// For the PenguinSlicer at `address`, of the form `settings::is_address` takes.
    pub fn new(address: &str) -> Self {
        Self { address: address.to_owned(), agent: update::agent() }
    }

    fn ask(&self, request: &Request) -> Result<http::Response<ureq::Body>, Error> {
        let mut asked =
            http::Request::builder().method(request.method).uri(format!("{}{}", self.address, request.path));
        for (name, value) in &request.headers {
            asked = asked.header(name, value);
        }
        match request.body_text() {
            Some(text) => {
                let whole_s = request.whole_s(text.len());
                let asked = asked.header("Content-Type", "application/json").body(text)?;
                self.run(asked, request.timeout_s, request.timeout_s, whole_s)
            }
            None => self.run(asked.body(())?, request.timeout_s, request.timeout_s, request.whole_s(0)),
        }
    }

    /// Each wait is limited for itself, one for the server's words by `silence_s`, and the whole by
    /// `whole_s`.
    fn run<S: AsSendBody>(
        &self,
        asked: http::Request<S>,
        timeout_s: f64,
        silence_s: f64,
        whole_s: Option<f64>,
    ) -> Result<http::Response<ureq::Body>, Error> {
        let at_most = |seconds| limit(seconds).max(Duration::from_millis(1));
        let (most, silence) = (Some(at_most(timeout_s)), Some(at_most(silence_s)));
        let asked = self
            .agent
            .configure_request(asked)
            .timeout_global(whole_s.map(at_most))
            .timeout_resolve(most)
            .timeout_connect(most)
            .timeout_recv_response(silence)
            .timeout_per_read(silence)
            .timeout_per_write(most)
            .build();
        self.agent.run(asked)
    }
}

impl Http for Https {
    fn send(&self, request: &Request) -> Result<Answer, NoAnswer> {
        let answer = self.ask(request).map_err(|error| failure(&error))?;
        let (head, body) = answer.into_parts();
        let headers = head.headers.iter().map(|(name, value)| {
            (name.as_str().to_owned(), String::from_utf8_lossy(value.as_bytes()).into_owned())
        });
        Ok(Answer { status: head.status.as_u16(), headers: headers.collect(), body: pieces(body) })
    }
}

fn pieces(body: ureq::Body) -> Body {
    let mut left = Some(body.into_reader());
    Box::new(std::iter::from_fn(move || {
        let mut piece = vec![0; PIECE];
        match left.as_mut()?.read(&mut piece) {
            Ok(0) => {
                left = None;
                None
            }
            Ok(count) => {
                piece.truncate(count);
                Some(Ok(piece))
            }
            Err(error) => {
                left = None;
                Some(Err(failure(&Error::from(error))))
            }
        }
    }))
}

/// A failure of the library as one of the words of the interface.
pub fn failure(error: &Error) -> NoAnswer {
    match error {
        Error::Io(error) => match error.kind() {
            io::ErrorKind::ConnectionReset | io::ErrorKind::BrokenPipe | io::ErrorKind::ConnectionAborted => {
                NoAnswer::Reset
            }
            io::ErrorKind::UnexpectedEof => NoAnswer::Closed,
            io::ErrorKind::TimedOut | io::ErrorKind::WouldBlock => NoAnswer::ReadTimeout,
            // The library of TLS gives its errors in this form too.
            io::ErrorKind::InvalidData => NoAnswer::NotSecure,
            _ => NoAnswer::NoConnection,
        },
        Error::Timeout(Timeout::Connect) => NoAnswer::ConnectTimeout,
        Error::Timeout(Timeout::Resolve) | Error::HostNotFound | Error::BadUri(_) => NoAnswer::NoName,
        Error::Timeout(_) | Error::BodyStalled => NoAnswer::ReadTimeout,
        Error::Tls(_) | Error::Rustls(_) | Error::TlsRequired => NoAnswer::NotSecure,
        // An answer that is no HTTP.
        Error::Protocol(_) => NoAnswer::Closed,
        _ => NoAnswer::NoConnection,
    }
}

#[cfg(test)]
mod tests {
    use std::io::Write;
    use std::net::{TcpListener, TcpStream};
    use std::sync::mpsc::{Receiver, channel};
    use std::thread::JoinHandle;

    use serde_json::json;

    use super::*;

    /// A server that takes one connection, reads one request and does `answer`. Its address, and a
    /// thread that ends with the request read.
    fn server(answer: impl FnOnce(TcpStream) + Send + 'static) -> (String, JoinHandle<String>) {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let address = format!("http://{}", listener.local_addr().unwrap());
        let serves = std::thread::spawn(move || {
            let (mut stream, _) = listener.accept().unwrap();
            let (mut read, mut piece) = (Vec::new(), [0; 1024]);
            loop {
                let text = String::from_utf8_lossy(&read).into_owned();
                if let Some((head, body)) = text.split_once("\r\n\r\n") {
                    let length = head
                        .to_lowercase()
                        .split_once("content-length: ")
                        .map_or(0, |(_, rest)| rest.lines().next().unwrap().trim().parse::<usize>().unwrap());
                    if body.len() >= length {
                        answer(stream);
                        return text;
                    }
                }
                let count = stream.read(&mut piece).unwrap();
                assert!(count > 0, "the request was cut short: {text}");
                read.extend_from_slice(&piece[..count]);
            }
        });
        (address, serves)
    }

    fn says(text: &'static str) -> impl FnOnce(TcpStream) + Send {
        move |mut stream| stream.write_all(text.as_bytes()).unwrap()
    }

    fn get(address: &str) -> Result<Answer, NoAnswer> {
        ask(address, None)
    }

    fn ask(address: &str, body: Option<serde_json::Value>) -> Result<Answer, NoAnswer> {
        let method = if body.is_some() { "POST" } else { "GET" };
        let headers = vec![("User-Agent".into(), "me/1".into()), ("X-One".into(), "1".into())];
        Https::new(address).send(&Request {
            method,
            path: "/a?b=c".into(),
            headers,
            body,
            timeout_s: 20.0,
            file: false,
        })
    }

    fn read(answer: Answer) -> Result<Vec<u8>, NoAnswer> {
        Ok(answer.body.collect::<Result<Vec<_>, _>>()?.concat())
    }

    #[test]
    fn a_request_goes_as_given_and_its_answer_comes_back() {
        let (address, serves) =
            server(says("HTTP/1.1 201 Made\r\nX-Two: 2\r\nContent-Length: 5\r\n\r\nhello"));
        let answer = ask(&address, Some(json!({"é": [1, 2]}))).unwrap();
        assert_eq!((answer.status, answer.header("x-two")), (201, Some("2")));
        assert_eq!(read(answer), Ok(b"hello".to_vec()));
        let sent = serves.join().unwrap();
        let (head, body) = sent.split_once("\r\n\r\n").unwrap();
        assert!(head.starts_with("POST /a?b=c HTTP/1.1\r\n"), "{head}");
        let head = head.to_lowercase();
        for line in ["user-agent: me/1", "x-one: 1", "content-type: application/json", "content-length: 18"] {
            assert_eq!(head.lines().filter(|own| *own == line).count(), 1, "{line} in {head}");
        }
        assert_eq!(body, r#"{"\u00e9": [1, 2]}"#);
    }

    #[test]
    fn a_redirect_and_an_error_are_answers() {
        for (text, status) in [
            ("HTTP/1.1 302 Found\r\nLocation: http://127.0.0.1:1/\r\nContent-Length: 0\r\n\r\n", 302),
            ("HTTP/1.1 503 No\r\nContent-Length: 0\r\n\r\n", 503),
        ] {
            let (address, serves) = server(says(text));
            assert_eq!(get(&address).unwrap().status, status);
            serves.join().unwrap();
        }
    }

    #[test]
    fn a_connection_that_fails_is_named() {
        let closed = TcpListener::bind("127.0.0.1:0").unwrap().local_addr().unwrap();
        assert_eq!(get(&format!("http://{closed}")).err(), Some(NoAnswer::NoConnection));
        let (address, serves) = server(drop);
        assert_eq!(get(&address).err(), Some(NoAnswer::Closed));
        serves.join().unwrap();
        let (address, serves) = server(says("HTTP/1.1 200 OK\r\nContent-Length: 9\r\n\r\ncut"));
        let answer = get(&address).unwrap();
        assert_eq!(read(answer), Err(NoAnswer::Closed));
        serves.join().unwrap();
    }

    /// The body of a request, which ends once the server has said all it says: what the server said is there
    /// before the wait for it begins, however slow the computer.
    struct EndsAfter(Receiver<()>);

    impl Read for EndsAfter {
        fn read(&mut self, _: &mut [u8]) -> io::Result<usize> {
            let _ = self.0.recv();
            Ok(0)
        }
    }

    #[test]
    fn silence_ends_a_request_before_its_answer_and_inside_it() {
        for text in ["", "HTTP/1.1 200 OK\r\nContent-Length: 9\r\n\r\ncut"] {
            let listener = TcpListener::bind("127.0.0.1:0").unwrap();
            let address = format!("http://{}", listener.local_addr().unwrap());
            let ((has_said, said), (go, over)) = (channel(), channel::<()>());
            let serves = std::thread::spawn(move || {
                let (mut stream, _) = listener.accept().unwrap();
                stream.write_all(text.as_bytes()).unwrap();
                drop(has_said);
                // Then nothing, until the request has ended.
                let _ = over.recv();
            });
            let mut body = EndsAfter(said);
            let asked = http::Request::builder().method("POST").uri(format!("{address}/"));
            let asked = asked.body(ureq::SendBody::from_reader(&mut body)).unwrap();
            let answer = Https::new(&address).run(asked, 20.0, 0.02, None).map_err(|error| failure(&error));
            assert_eq!(answer.is_ok(), !text.is_empty());
            let ended = answer.and_then(|answer| pieces(answer.into_body()).collect::<Result<Vec<_>, _>>());
            assert_eq!(ended, Err(NoAnswer::ReadTimeout), "{text:?}");
            drop(go);
            serves.join().unwrap();
        }
    }

    /// A byte at a time, without a silence. Only the end of the whole request ends such an answer.
    #[test]
    fn an_answer_that_trickles_in_has_an_end_and_a_file_has_none() {
        let trickles = |bytes: usize| {
            let listener = TcpListener::bind("127.0.0.1:0").unwrap();
            let address = format!("http://{}", listener.local_addr().unwrap());
            let serves = std::thread::spawn(move || {
                let (mut stream, _) = listener.accept().unwrap();
                let head = format!("HTTP/1.1 200 OK\r\nContent-Length: {bytes}\r\n\r\n");
                let _ = stream.write_all(head.as_bytes());
                // Until the other end has gone, or has them all.
                (0..bytes).all(|_| stream.write_all(b"x").is_ok());
                // Its request, unread, would break the connection off.
                let _ = stream.read(&mut [0; 1024]);
            });
            (address, serves)
        };
        let fetch = |address: &str, whole_s| {
            let https = Https::new(address);
            let asked = http::Request::builder().uri(format!("{address}/")).body(()).unwrap();
            https.run(asked, 20.0, 20.0, whole_s).map_err(|error| failure(&error)).and_then(|answer| {
                pieces(answer.into_body()).collect::<Result<Vec<_>, _>>().map(|all| all.concat().len())
            })
        };
        let (address, serves) = trickles(usize::MAX);
        assert_eq!(fetch(&address, Some(0.1)), Err(NoAnswer::ReadTimeout));
        serves.join().unwrap();
        let (address, serves) = trickles(30);
        assert_eq!(fetch(&address, None), Ok(30));
        serves.join().unwrap();
    }

    #[test]
    fn each_failure_of_the_library_has_its_word() {
        let io = |kind: io::ErrorKind| Error::Io(kind.into());
        for (error, word) in [
            (io(io::ErrorKind::ConnectionReset), NoAnswer::Reset),
            (io(io::ErrorKind::HostUnreachable), NoAnswer::NoConnection),
            (Error::HostNotFound, NoAnswer::NoName),
            (Error::Timeout(Timeout::Connect), NoAnswer::ConnectTimeout),
            (Error::Timeout(Timeout::PerRead), NoAnswer::ReadTimeout),
            (Error::Tls("no"), NoAnswer::NotSecure),
            (Error::Rustls(rustls::Error::DecryptError), NoAnswer::NotSecure),
            (Error::ConnectionFailed, NoAnswer::NoConnection),
        ] {
            assert_eq!(failure(&error), word, "{error}");
        }
    }
}
