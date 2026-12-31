use serde::Serialize;

#[derive(Debug, Clone, Copy, PartialEq, Serialize)]
pub enum Kind {
    Iban,
    SteuerId,
    Email,
}

/// A hit. Only the redacted form is stored, so reports cannot leak the raw value.
#[derive(Debug, Serialize)]
pub struct Finding {
    pub file: String,
    pub line: usize,
    pub kind: Kind,
    pub redacted: String,
}

impl Finding {
    pub fn new(file: &str, line: usize, kind: Kind, raw: &str) -> Self {
        Self { file: file.to_string(), line, kind, redacted: redact(kind, raw) }
    }
}

fn redact(kind: Kind, raw: &str) -> String {
    let c: Vec<char> = raw.chars().filter(|c| !c.is_whitespace()).collect();
    let tail: String = c[c.len().saturating_sub(2)..].iter().collect();
    match kind {
        Kind::Iban => format!("{}****{}", c.iter().take(2).collect::<String>(), tail),
        Kind::SteuerId => format!("*********{tail}"),
        Kind::Email => format!("{}***@***", c.first().copied().unwrap_or('*')),
    }
}
