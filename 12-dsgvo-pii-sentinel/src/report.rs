use crate::models::Finding;

pub fn console(f: &[Finding]) -> String {
    f.iter().map(|x| format!("{}:{}  {:?}  {}\n", x.file, x.line, x.kind, x.redacted)).collect()
}

pub fn json(f: &[Finding]) -> serde_json::Result<String> {
    serde_json::to_string_pretty(f)
}

/// Quote every cell and defuse spreadsheet formulas.
fn cell(s: &str) -> String {
    let guard = if s.starts_with(['=', '+', '-', '@']) { "'" } else { "" };
    format!("\"{guard}{}\"", s.replace('"', "\"\""))
}

/// Semicolon separated with BOM, so German Excel opens it correctly.
pub fn csv(f: &[Finding]) -> String {
    let mut out = String::from("\u{feff}Datei;Zeile;Typ;Wert\r\n");
    for x in f {
        out += &format!("{};{};{:?};{}\r\n", cell(&x.file), x.line, x.kind, cell(&x.redacted));
    }
    out
}
