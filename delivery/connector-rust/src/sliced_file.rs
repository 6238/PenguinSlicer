//! The G-code out of a sliced file, which is a zip, for a Prusa: PrusaLink takes G-code alone. It goes from
//! the one file to the other in pieces, since a print's G-code may be of hundreds of megabytes.

use std::fs::File;
use std::io::{self, BufWriter, Read, Seek, SeekFrom, Write};
use std::path::Path;

use miniz_oxide::inflate::TINFLStatus;
use miniz_oxide::inflate::core::{DecompressorOxide, TINFL_LZ_DICT_SIZE, decompress, inflate_flags};

/// The one plate's G-code, where contracts/sliced-file.md has it.
const GCODE: &str = "Metadata/plate_1.gcode";
const PIECE: usize = 64 * 1024;
/// A zip ends with a record of 22 bytes and a comment of at most 65,535.
const MOST_END: u64 = 22 + 0xffff;
/// Far more than the list of a sliced file's parts.
const MOST_LIST: u64 = 16 << 20;
/// What a size or a place reads when the real one is in the entry's 64-bit field.
const IN_64: u64 = 0xffff_ffff;

fn wrong(what: &str) -> io::Error {
    io::Error::new(io::ErrorKind::InvalidData, format!("the sliced file {what}"))
}

/// Little-endian numbers at a place of `bytes`.
struct At<'a>(&'a [u8]);

impl At<'_> {
    fn number(&self, at: usize, length: usize) -> io::Result<u64> {
        let bytes = self.0.get(at..at + length).ok_or_else(|| wrong("is cut short"))?;
        Ok(bytes.iter().rev().fold(0, |number, byte| number << 8 | u64::from(*byte)))
    }
}

/// Where the G-code is in the zip.
#[derive(Debug, PartialEq, Eq)]
struct Entry {
    method: u64,
    crc: u32,
    packed: u64,
    size: u64,
    header: u64,
}

fn read_at(file: &mut File, at: u64, length: u64) -> io::Result<Vec<u8>> {
    file.seek(SeekFrom::Start(at))?;
    let mut bytes = Vec::new();
    file.take(length).read_to_end(&mut bytes)?;
    if bytes.len() as u64 == length { Ok(bytes) } else { Err(wrong("is cut short")) }
}

fn find(file: &mut File) -> io::Result<Entry> {
    let length = file.seek(SeekFrom::End(0))?;
    let from = length.saturating_sub(MOST_END);
    let end = read_at(file, from, length - from)?;
    let at = end.windows(4).rposition(|four| four == b"PK\x05\x06").ok_or_else(|| wrong("is no zip"))?;
    let last = At(&end[at..]);
    let (mut size, mut place) = (last.number(12, 4)?, last.number(16, 4)?);
    if (size == IN_64 || place == IN_64) && at >= 20 && end[at - 20..].starts_with(b"PK\x06\x07") {
        let wide = read_at(file, At(&end[at - 20..]).number(8, 8)?, 56)?;
        (size, place) = (At(&wide).number(40, 8)?, At(&wide).number(48, 8)?);
    }
    if size > MOST_LIST {
        return Err(wrong("has too long a list of its parts"));
    }
    let list = read_at(file, place, size)?;
    let mut rest = &list[..];
    while rest.starts_with(b"PK\x01\x02") {
        let own = At(rest);
        let [name, extra, comment] = [28, 30, 32].map(|at| own.number(at, 2).map(|length| length as usize));
        let (name, extra, comment) = (name?, extra?, comment?);
        let end = 46 + name + extra + comment;
        if rest.len() < end {
            return Err(wrong("is cut short"));
        }
        if &rest[46..46 + name] == GCODE.as_bytes() {
            return entry(&own, &rest[46 + name..46 + name + extra]);
        }
        rest = &rest[end..];
    }
    Err(wrong("holds no G-code"))
}

fn entry(own: &At, extra: &[u8]) -> io::Result<Entry> {
    let mut entry = Entry {
        method: own.number(10, 2)?,
        crc: own.number(16, 4)? as u32,
        packed: own.number(20, 4)?,
        size: own.number(24, 4)?,
        header: own.number(42, 4)?,
    };
    let (extra, mut at) = (At(extra), 0);
    while at + 4 <= extra.0.len() {
        let length = extra.number(at + 2, 2)? as usize;
        if extra.number(at, 2)? == 1 {
            // Those that did not fit, and only those, in this order.
            let mut wide = at + 4;
            for field in [&mut entry.size, &mut entry.packed, &mut entry.header] {
                if *field == IN_64 {
                    *field = extra.number(wide, 8)?;
                    wide += 8;
                }
            }
        }
        at += 4 + length;
    }
    Ok(entry)
}

/// The zip's check of what it holds, over the pieces as they come.
struct Crc(u32);

const CRC_TABLE: [u32; 256] = {
    let mut table = [0; 256];
    let mut at = 0;
    while at < 256 {
        let mut value = at as u32;
        let mut bit = 0;
        while bit < 8 {
            value = if value & 1 == 1 { value >> 1 ^ 0xedb8_8320 } else { value >> 1 };
            bit += 1;
        }
        table[at] = value;
        at += 1;
    }
    table
};

impl Crc {
    fn take(&mut self, bytes: &[u8]) {
        for byte in bytes {
            self.0 = CRC_TABLE[usize::from(self.0 as u8 ^ byte)] ^ self.0 >> 8;
        }
    }
}

/// Writes, counts and checks what comes out.
struct Out<'a> {
    to: &'a mut dyn Write,
    crc: Crc,
    size: u64,
    most: u64,
}

impl Out<'_> {
    fn take(&mut self, bytes: &[u8]) -> io::Result<()> {
        self.size += bytes.len() as u64;
        if self.size > self.most {
            return Err(wrong("holds more G-code than it says"));
        }
        self.crc.take(bytes);
        self.to.write_all(bytes)
    }
}

/// Write the G-code of the sliced file `from` to `to`, and its size. An error leaves no whole file: what is
/// written is checked against the length and the checksum the zip gives.
pub fn take_gcode(from: &Path, to: &Path) -> io::Result<u64> {
    let mut file = File::open(from)?;
    let entry = find(&mut file)?;
    let head = read_at(&mut file, entry.header, 30)?;
    if !head.starts_with(b"PK\x03\x04") {
        return Err(wrong("does not have its G-code where it says"));
    }
    let skip = 30 + At(&head).number(26, 2)? + At(&head).number(28, 2)?;
    file.seek(SeekFrom::Start(entry.header + skip))?;
    let mut packed = file.take(entry.packed);
    let mut writer = BufWriter::new(File::create(to)?);
    let mut out = Out { to: &mut writer, crc: Crc(!0), size: 0, most: entry.size };
    match entry.method {
        0 => {
            let mut piece = vec![0; PIECE];
            loop {
                let count = packed.read(&mut piece)?;
                if count == 0 {
                    break;
                }
                out.take(&piece[..count])?;
            }
        }
        8 => inflate(&mut packed, &mut out)?,
        _ => return Err(wrong("is packed in a way this version does not read")),
    }
    if out.size != entry.size || !out.crc.0 != entry.crc {
        return Err(wrong("holds other G-code than it says"));
    }
    writer.flush()?;
    Ok(entry.size)
}

fn inflate(packed: &mut dyn Read, out: &mut Out) -> io::Result<()> {
    let mut state = Box::<DecompressorOxide>::default();
    // The last 32 kB are looked back at, so it goes round.
    let mut window = vec![0; TINFL_LZ_DICT_SIZE];
    let mut piece = vec![0; PIECE];
    let (mut from, mut held, mut at) = (0, 0, 0);
    loop {
        if from == held {
            (from, held) = (0, packed.read(&mut piece)?);
        }
        let more = if held > 0 { inflate_flags::TINFL_FLAG_HAS_MORE_INPUT } else { 0 };
        let (status, read, made) = decompress(&mut state, &piece[from..held], &mut window, at, more);
        from += read;
        out.take(&window[at..at + made])?;
        at = (at + made) % window.len();
        match status {
            TINFLStatus::Done => return Ok(()),
            TINFLStatus::HasMoreOutput => {}
            TINFLStatus::NeedsMoreInput if held > 0 => {}
            _ => return Err(wrong("could not be unpacked")),
        }
    }
}

#[cfg(test)]
pub(crate) mod tests {
    use miniz_oxide::deflate::compress_to_vec;

    use super::*;
    use crate::fakes::Folder;

    fn crc(bytes: &[u8]) -> u32 {
        let mut crc = Crc(!0);
        crc.take(bytes);
        !crc.0
    }

    /// A zip of these parts. `wide` puts the sizes and places where the 64-bit form has them.
    pub fn zip(parts: &[(&str, &[u8])], method: u16, wide: bool) -> Vec<u8> {
        let (mut out, mut list) = (vec![], vec![]);
        let short = |own: usize| (own as u16).to_le_bytes();
        for (name, content) in parts {
            let packed = if method == 8 { compress_to_vec(content, 6) } else { content.to_vec() };
            let header = out.len();
            let sums = [crc(content), packed.len() as u32, content.len() as u32];
            out.extend(b"PK\x03\x04\x14\0\0\0");
            out.extend([&method.to_le_bytes()[..], &[0; 4]].concat());
            sums.iter().for_each(|sum| out.extend(sum.to_le_bytes()));
            out.extend([&short(name.len())[..], &[0; 2], name.as_bytes(), &packed].concat());
            let (mut sums, mut extra, mut place) = (sums, vec![], header as u32);
            if wide {
                extra = [&[9, 0, 1, 0, 7][..], &[1, 0, 24, 0]].concat();
                for own in [content.len(), packed.len(), header] {
                    extra.extend((own as u64).to_le_bytes());
                }
                (sums[1], sums[2], place) = (u32::MAX, u32::MAX, u32::MAX);
            }
            list.extend(b"PK\x01\x02\x14\0\x14\0\0\0");
            list.extend([&method.to_le_bytes()[..], &[0; 4]].concat());
            sums.iter().for_each(|sum| list.extend(sum.to_le_bytes()));
            list.extend([&short(name.len())[..], &short(extra.len()), &[0; 10]].concat());
            list.extend(place.to_le_bytes());
            list.extend([name.as_bytes(), &extra].concat());
        }
        let (at, size) = (out.len(), list.len());
        out.extend(&list);
        let (mut shown_at, mut shown_size) = (at as u32, size as u32);
        if wide {
            let wide_at = out.len() as u64;
            out.extend([&b"PK\x06\x06"[..], &[0; 36]].concat());
            out.extend([(size as u64).to_le_bytes(), (at as u64).to_le_bytes()].concat());
            out.extend([&b"PK\x06\x07\0\0\0\0"[..], &wide_at.to_le_bytes(), &[1, 0, 0, 0]].concat());
            (shown_at, shown_size) = (u32::MAX, u32::MAX);
        }
        out.extend([&b"PK\x05\x06\0\0\0\0"[..], &short(parts.len()), &short(parts.len())].concat());
        out.extend([shown_size.to_le_bytes(), shown_at.to_le_bytes()].concat());
        out.extend(b"\x05\0hello");
        out
    }

    fn taken(zip: &[u8]) -> Result<Vec<u8>, String> {
        let folder = Folder::new();
        let (from, to) = (folder.path().join("a.gcode.3mf"), folder.path().join("a.gcode"));
        std::fs::write(&from, zip).unwrap();
        let size = take_gcode(&from, &to).map_err(|error| error.to_string())?;
        let gcode = std::fs::read(&to).unwrap();
        assert_eq!(size, gcode.len() as u64);
        Ok(gcode)
    }

    /// Longer than each buffer, and not of one letter.
    fn gcode() -> Vec<u8> {
        (0..40_000)
            .map(|n| format!("G1 X{} Y{} E{}\n", n % 211, n % 97, n * 7919 % 10_007))
            .collect::<String>()
            .into()
    }

    #[test]
    fn the_g_code_comes_out_whole_however_it_is_packed() {
        assert_eq!(crc(b"123456789"), 0xcbf4_3926);
        let gcode = gcode();
        let parts = [("3D/3dmodel.model", &b"<model/>"[..]), (GCODE, &gcode), ("Metadata/plate_1.png", b"x")];
        for (method, wide) in [(0, false), (8, false), (8, true)] {
            assert!(taken(&zip(&parts, method, wide)).unwrap() == gcode, "{method} {wide}");
        }
        assert_eq!(taken(&zip(&[(GCODE, b"")], 8, false)).unwrap(), b"");
    }

    #[test]
    fn a_file_that_is_not_whole_is_refused() {
        let gcode = gcode();
        let right = zip(&[(GCODE, &gcode)], 8, false);
        let changed = |at: usize| {
            let mut own = right.clone();
            own[at] ^= 0x10;
            own
        };
        // In the packed G-code, and in its checksum in the list.
        let list = right.windows(4).position(|four| four == b"PK\x01\x02").unwrap();
        for wrong in
            [changed(20_000), changed(list + 16), changed(list + 24), changed(1), right[100..].to_vec()]
        {
            assert!(taken(&wrong).is_err());
        }
        assert_eq!(taken(b"no zip").unwrap_err(), "the sliced file is no zip");
        assert_eq!(taken(&zip(&[("x", b"y")], 0, false)).unwrap_err(), "the sliced file holds no G-code");
    }
}
