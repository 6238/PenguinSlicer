//! Signs what it reads with a made-up key, as the owner signs a connector version with minisign: the key
//! pair is made in the file named, when it is not there yet. It says the public key and then the signature.
//! Never released.

use std::io::{Cursor, Read};

use minisign::{KeyAlgorithm, KeyPair, PublicKey, SecretKeyBox};

fn main() {
    let file = std::env::args_os().nth(1).expect("the file of the made-up key");
    if !std::path::Path::new(&file).exists() {
        let made = KeyPair::generate_unencrypted_keypair(KeyAlgorithm::Ed25519).unwrap();
        std::fs::write(&file, made.sk.to_box(None).unwrap().into_string()).unwrap();
    }
    let kept = SecretKeyBox::from_string(&std::fs::read_to_string(&file).unwrap()).unwrap();
    let secret = kept.into_unencrypted_secret_key().unwrap();
    let public = PublicKey::from_secret_key(&secret).unwrap();
    let mut statement = Vec::new();
    std::io::stdin().read_to_end(&mut statement).unwrap();
    let signature = minisign::sign(Some(&public), &secret, Cursor::new(statement), None, None).unwrap();
    println!("{}", public.to_base64());
    print!("{}", signature.into_string());
}
