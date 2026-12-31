use crate::models::Kind;
use regex::Regex;
use std::sync::OnceLock;

fn patterns() -> &'static [(Kind, Regex)] {
    static P: OnceLock<Vec<(Kind, Regex)>> = OnceLock::new();
    P.get_or_init(|| {
        [
            // German IBAN, compact or in groups of four.
            (Kind::Iban, r"\bDE[0-9]{2}(?: ?[0-9]{4}){4} ?[0-9]{2}\b"),
            // Steuer-ID: 11 digits, compact or written 2-3-3-3.
            (Kind::SteuerId, r"\b[1-9][0-9] ?[0-9]{3} ?[0-9]{3} ?[0-9]{3}\b"),
            (Kind::Email, r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
        ]
        .into_iter()
        .map(|(k, r)| (k, Regex::new(r).expect("static regex is valid")))
        .collect()
    })
}

/// ISO 13616: move the first four characters to the end, then mod 97 must be 1.
pub fn iban_ok(s: &str) -> bool {
    let c: Vec<char> = s.chars().filter(|c| !c.is_whitespace()).collect();
    if c.len() < 5 {
        return false;
    }
    let mut rem = 0u32;
    for ch in c[4..].iter().chain(&c[..4]) {
        match ch.to_digit(36) {
            Some(v) if v < 10 => rem = (rem * 10 + v) % 97,
            Some(v) => rem = (rem * 100 + v) % 97,
            None => return false,
        }
    }
    rem == 1
}

/// Check digit of the Steuer-ID (ISO 7064 MOD 11,10).
pub fn steuer_id_ok(s: &str) -> bool {
    let d: Vec<u32> = s.chars().filter_map(|c| c.to_digit(10)).collect();
    if d.len() != 11 || d[0] == 0 {
        return false;
    }
    let mut p = 10;
    for &x in &d[..10] {
        let mut sum = (x + p) % 10;
        if sum == 0 {
            sum = 10;
        }
        p = (sum * 2) % 11;
    }
    (11 - p) % 10 == d[10]
}

/// Every validated match in one line of text.
pub fn find_in_line(line: &str) -> Vec<(Kind, &str)> {
    let mut hits = Vec::new();
    for (kind, re) in patterns() {
        for m in re.find_iter(line) {
            let valid = match kind {
                Kind::Iban => iban_ok(m.as_str()),
                Kind::SteuerId => steuer_id_ok(m.as_str()),
                Kind::Email => true,
            };
            if valid {
                hits.push((*kind, m.as_str()));
            }
        }
    }
    hits
}
