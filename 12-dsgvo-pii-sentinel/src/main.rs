use clap::{Parser, ValueEnum};
use dsgvo_pii_sentinel::{report, scanner};
use std::{fs, path::PathBuf, process::ExitCode};

#[derive(Clone, ValueEnum)]
enum Format {
    Console,
    Json,
    Csv,
}

/// Findet personenbezogene Daten (IBAN, Steuer-ID, E-Mail) in Textdateien.
#[derive(Parser)]
#[command(version, about)]
struct Args {
    /// Datei oder Verzeichnis
    path: PathBuf,
    #[arg(short, long, value_enum, default_value = "console")]
    format: Format,
    /// Bericht in Datei schreiben
    #[arg(short, long)]
    output: Option<PathBuf>,
    /// Größere Dateien überspringen (MB)
    #[arg(long, default_value_t = 10)]
    max_mb: u64,
}

fn run(a: Args) -> Result<bool, Box<dyn std::error::Error>> {
    if !a.path.exists() {
        return Err(format!("Pfad nicht gefunden: {}", a.path.display()).into());
    }
    let r = scanner::scan(&a.path, a.max_mb.saturating_mul(1024 * 1024));
    let text = match a.format {
        Format::Console => report::console(&r.findings),
        Format::Json => report::json(&r.findings)?,
        Format::Csv => report::csv(&r.findings),
    };
    match a.output {
        Some(p) => fs::write(p, text)?,
        None => println!("{text}"),
    }
    for s in &r.skipped {
        eprintln!("Übersprungen: {s}");
    }
    eprintln!(
        "{} Dateien geprüft, {} übersprungen, {} Treffer",
        r.files_scanned,
        r.skipped.len(),
        r.findings.len()
    );
    Ok(!r.findings.is_empty())
}

/// Exit codes: 0 = sauber, 1 = Treffer, 2 = Fehler.
fn main() -> ExitCode {
    match run(Args::parse()) {
        Ok(false) => ExitCode::SUCCESS,
        Ok(true) => ExitCode::from(1),
        Err(e) => {
            eprintln!("Fehler: {e}");
            ExitCode::from(2)
        }
    }
}
