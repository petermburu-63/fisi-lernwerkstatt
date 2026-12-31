use crate::{models::Finding, patterns::find_in_line};
use std::{fs, path::Path};
use walkdir::WalkDir;

#[derive(Default)]
pub struct ScanResult {
    pub findings: Vec<Finding>,
    pub files_scanned: usize,
    /// Files that were NOT checked, with the reason.
    pub skipped: Vec<String>,
}

/// UTF-16 with BOM is decoded properly; everything else is read as lossy UTF-8.
fn decode(bytes: &[u8]) -> Option<String> {
    let utf16 = |f: fn([u8; 2]) -> u16| {
        let units: Vec<u16> = bytes[2..].chunks_exact(2).map(|c| f([c[0], c[1]])).collect();
        String::from_utf16_lossy(&units)
    };
    match bytes {
        [0xFF, 0xFE, ..] => Some(utf16(u16::from_le_bytes)),
        [0xFE, 0xFF, ..] => Some(utf16(u16::from_be_bytes)),
        _ if bytes.iter().take(8192).any(|&b| b == 0) => None, // binary
        _ => Some(String::from_utf8_lossy(bytes).into_owned()),
    }
}

pub fn scan(root: &Path, max_bytes: u64) -> ScanResult {
    let mut out = ScanResult::default();
    let walker = WalkDir::new(root).into_iter().filter_entry(|e| {
        e.depth() == 0 || !matches!(e.file_name().to_str(), Some(".git" | "target"))
    });
    for entry in walker {
        let entry = match entry {
            Ok(e) => e,
            Err(e) => {
                out.skipped.push(e.to_string());
                continue;
            }
        };
        if !entry.file_type().is_file() {
            continue;
        }
        let name = entry.path().display().to_string();
        if entry.metadata().map_or(true, |m| m.len() > max_bytes) {
            out.skipped.push(format!("{name}: too large or unreadable"));
            continue;
        }
        let text = match fs::read(entry.path()).map(|b| decode(&b)) {
            Ok(Some(t)) => t,
            Ok(None) => {
                out.skipped.push(format!("{name}: binary"));
                continue;
            }
            Err(e) => {
                out.skipped.push(format!("{name}: {e}"));
                continue;
            }
        };
        out.files_scanned += 1;
        for (i, line) in text.lines().enumerate() {
            for (kind, raw) in find_in_line(line) {
                out.findings.push(Finding::new(&name, i + 1, kind, raw));
            }
        }
    }
    out
}
