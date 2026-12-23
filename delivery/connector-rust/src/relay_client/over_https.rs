//! `ports::Http` of the released program, over the library `ureq`: http or https, as the address
//! says, with the certificates the computer trusts and its proxy settings.

use std::io::{self, Read};
use std::time::Duration;

use ureq::http;
use ureq::{Agent, AsSendBody, Error, Timeout};

use crate::ports::{Answer, Body, Http, NoAnswer, Request, length};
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
                self.run(asked.header("Content-Type", "application/json").body(text)?, request.timeout_s)
            }
            None => self.run(asked.body(())?, request.timeout_s),
        }
    }

    /// Each wait is limited for itself, so that a file may take as long as it likes while its bytes
    /// come.
    fn run<S: AsSendBody>(
        &self,
        asked: http::Request<S>,
        timeout_s: f64,
    ) -> Result<http::Response<ureq::Body>, Error> {
        let most = Some(length(timeout_s).max(Duration::from_millis(1)));
        let asked = self
            .agent
            .configure_request(asked)
            .timeout_resolve(most)
            .timeout_connect(most)
            .timeout_recv_response(most)
            .timeout_per_read(most)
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

    /// Twenty seconds, which only a fault meets.
    fn get(address: &str) -> Result<Answer, NoAnswer> {
        ask(address, None, 20.0)
    }

    fn ask(address: &str, body: Option<serde_json::Value>, timeout_s: f64) -> Result<Answer, NoAnswer> {
        let method = if body.is_some() { "POST" } else { "GET" };
        let headers = vec![("User-Agent".into(), "me/1".into()), ("X-One".into(), "1".into())];
        Https::new(address).send(&Request { method, path: "/a?b=c".into(), headers, body, timeout_s })
    }

    fn read(answer: Answer) -> Result<Vec<u8>, NoAnswer> {
        Ok(answer.body.collect::<Result<Vec<_>, _>>()?.concat())
    }

    #[test]
    fn a_request_goes_as_given_and_its_answer_comes_back() {
        let (address, serves) =
            server(says("HTTP/1.1 201 Made\r\nX-Two: 2\r\nContent-Length: 5\r\n\r\nhello"));
        let answer = ask(&address, Some(json!({"é": [1, 2]})), 20.0).unwrap();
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

    /// The wait is the request's own, here a twentieth of a second.
    #[test]
    fn silence_ends_a_request_before_its_answer_and_inside_it() {
        for (text, before) in [("", true), ("HTTP/1.1 200 OK\r\nContent-Length: 9\r\n\r\ncut", false)] {
            let (over, end) = std::sync::mpsc::channel::<()>();
            let (address, serves) = server(move |mut stream| {
                stream.write_all(text.as_bytes()).unwrap();
                // Silent until the test is done.
                let _ = end.recv();
            });
            let answer = ask(&address, None, 0.05);
            assert_eq!(answer.is_err(), before);
            assert_eq!(answer.and_then(read), Err(NoAnswer::ReadTimeout));
            drop(over);
            serves.join().unwrap();
        }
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
