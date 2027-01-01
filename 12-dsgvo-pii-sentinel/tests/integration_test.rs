// All values below are public test numbers, not real people's data.
use dsgvo_pii_sentinel::{models::Kind, patterns::find_in_line, report, scanner};
use std::fs;
use std::path::Path;

#[test]
fn finds_valid_iban_and_steuer_id() {
    let hits = find_in_line("IBAN DE89 3704 0044 0532 0130 00, ID 86095742719");
    let kinds: Vec<Kind> = hits.iter().map(|h| h.0).collect();
    assert_eq!(kinds, vec![Kind::Iban, Kind::SteuerId]);
}

#[test]
fn rejects_wrong_check_digits() {
    assert!(find_in_line("DE88370400440532013000 86095742718").is_empty());
}

#[test]
fn scans_utf16_and_never_leaks_raw_value() {
    let dir = std::env::temp_dir().join(format!("sentinel-{}", std::process::id()));
    fs::create_dir_all(&dir).unwrap();
    let mut bytes = vec![0xFF, 0xFE];
    for u in "DE89370400440532013000".encode_utf16() {
        bytes.extend(u.to_le_bytes());
    }
    fs::write(dir.join("a.txt"), bytes).unwrap();
    let r = scanner::scan(&dir, 1024);
    fs::remove_dir_all(&dir).unwrap();
    assert_eq!(r.findings.len(), 1);
    assert!(!report::json(&r.findings).unwrap().contains("370400440532"));
}

// ===== Synthetisches Testkorpus: True Positives =====

#[test]
fn true_positive_iban_compact() {
    let hits = find_in_line("DE89370400440532013000");
    assert_eq!(hits.len(), 1);
    assert_eq!(hits[0].0, Kind::Iban);
    assert_eq!(hits[0].1, "DE89370400440532013000");
}

#[test]
fn true_positive_iban_grouped() {
    let hits = find_in_line("DE89 3704 0044 0532 0130 00");
    assert_eq!(hits.len(), 1);
    assert_eq!(hits[0].0, Kind::Iban);
}

#[test]
fn true_positive_steuer_id_compact() {
    let hits = find_in_line("86095742719");
    assert_eq!(hits.len(), 1);
    assert_eq!(hits[0].0, Kind::SteuerId);
    assert_eq!(hits[0].1, "86095742719");
}

#[test]
fn true_positive_steuer_id_grouped() {
    let hits = find_in_line("86 095 742 719");
    assert_eq!(hits.len(), 1);
    assert_eq!(hits[0].0, Kind::SteuerId);
}

#[test]
fn true_positive_email() {
    let hits = find_in_line("user@example.com");
    assert_eq!(hits.len(), 1);
    assert_eq!(hits[0].0, Kind::Email);
}

#[test]
fn true_positive_multiple_per_line() {
    let hits = find_in_line("IBAN: DE89370400440532013000, SteuerID: 86095742719, Mail: test@mail.de");
    let kinds: Vec<Kind> = hits.iter().map(|h| h.0).collect();
    assert_eq!(kinds, vec![Kind::Iban, Kind::SteuerId, Kind::Email]);
}

// ===== Synthetisches Testkorpus: False Positives (Regex matcht, aber Prüfziffer falsch) =====

#[test]
fn false_positive_iban_wrong_check_digit() {
    // DE88... hat falsche Prüfziffer (muss DE89 sein für dieses Beispiel)
    let hits = find_in_line("DE88370400440532013000");
    assert!(hits.is_empty(), "IBAN mit falscher Prüfziffer darf nicht gematcht werden");
}

#[test]
fn false_positive_steuer_id_wrong_check_digit() {
    // 86095742718 hat falsche Prüfziffer (richtig: 9)
    let hits = find_in_line("86095742718");
    assert!(hits.is_empty(), "Steuer-ID mit falscher Prüfziffer darf nicht gematcht werden");
}

#[test]
fn false_positive_iban_wrong_country_code() {
    // FR statt DE – Regex matcht, aber iban_ok prüft nur DE-Format (Länge)
    // Aktuelle Implementierung: Regex erlaubt nur DE, also 0 Treffer erwartet
    let hits = find_in_line("FR1420041010050500013M02606");
    assert!(hits.is_empty(), "Nicht-DE-IBANs werden von Regex nicht erfasst");
}

#[test]
fn false_positive_steuer_id_leading_zero() {
    // Steuer-ID darf nicht mit 0 beginnen
    let hits = find_in_line("06095742719");
    assert!(hits.is_empty(), "Steuer-ID mit führender 0 ist ungültig");
}

#[test]
fn false_positive_email_no_tld() {
    let hits = find_in_line("user@localhost");
    assert!(hits.is_empty(), "E-Mail ohne TLD wird nicht erfasst");
}

#[test]
fn false_positive_email_double_at() {
    let hits = find_in_line("user@@example.com");
    assert!(hits.is_empty(), "Doppeltes @ wird nicht erfasst");
}

// ===== Edge Cases =====

#[test]
fn edge_case_iban_whitespace_variations() {
    // Tabs, multiple spaces
    let hits = find_in_line("DE89\t3704\t0044\t0532\t0130\t00");
    assert_eq!(hits.len(), 1);
    assert_eq!(hits[0].0, Kind::Iban);
}

#[test]
fn edge_case_steuer_id_mixed_grouping() {
    let hits = find_in_line("8609 5742 719");
    assert_eq!(hits.len(), 1);
    assert_eq!(hits[0].0, Kind::SteuerId);
}

#[test]
fn edge_case_overlapping_matches_not_duplicated() {
    // IBAN enthält Teilmuster, die wie Steuer-ID aussehen könnten
    let hits = find_in_line("DE89370400440532013000");
    let kinds: Vec<Kind> = hits.iter().map(|h| h.0).collect();
    assert_eq!(kinds, vec![Kind::Iban]); // Nur IBAN, keine Steuer-ID extrahiert
}

// ===== Datei-Scanner Integration =====

#[test]
fn scan_directory_with_multiple_files_and_skip_binary() {
    let dir = std::env::temp_dir().join(format!("sentinel-scan-{}", std::process::id()));
    fs::create_dir_all(&dir).unwrap();
    
    // Gültige Textdatei
    fs::write(dir.join("valid.txt"), "IBAN DE89370400440532013000\nSteuerID 86095742719").unwrap();
    
    // Binärdatei (enthält NUL)
    let mut bin = vec![0u8; 100];
    bin[10] = 0x00;
    fs::write(dir.join("binary.dat"), &bin).unwrap();
    
    // UTF-16 LE mit BOM
    let mut utf16 = vec![0xFF, 0xFE];
    for u in "DE89370400440532013000".encode_utf16() {
        utf16.extend(u.to_le_bytes());
    }
    fs::write(dir.join("utf16.txt"), &utf16).unwrap();
    
    // Zu große Datei (wird übersprungen)
    fs::write(dir.join("large.txt"), vec![b'x'; 2048]).unwrap();
    
    let r = scanner::scan(&dir, 1024); // max_bytes = 1024
    fs::remove_dir_all(&dir).unwrap();
    
    // valid.txt: 2 Treffer
    // utf16.txt: 1 Treffer (IBAN)
    // binary.dat: skipped
    // large.txt: skipped (too large)
    assert_eq!(r.findings.len(), 3);
    assert_eq!(r.files_scanned, 2); // valid.txt + utf16.txt (binary + large skipped)
    assert_eq!(r.skipped.len(), 2);
    
    // Prüfe Maskierung im JSON
    let json = report::json(&r.findings).unwrap();
    assert!(!json.contains("370400440532"));
    assert!(!json.contains("86095742719"));
    assert!(json.contains("Iban"));
    assert!(json.contains("SteuerId"));
}

#[test]
fn scan_reports_skipped_files_with_reason() {
    let dir = std::env::temp_dir().join(format!("sentinel-skip-{}", std::process::id()));
    fs::create_dir_all(&dir).unwrap();
    
    let mut bin = vec![0u8; 100];
    bin[10] = 0x00;
    fs::write(dir.join("binary.dat"), &bin).unwrap();
    
    let r = scanner::scan(&dir, 1024);
    fs::remove_dir_all(&dir).unwrap();
    
    assert_eq!(r.files_scanned, 0);
    assert_eq!(r.skipped.len(), 1);
    assert!(r.skipped[0].contains("binary"));
}

#[test]
fn scan_respects_max_bytes_limit() {
    let dir = std::env::temp_dir().join(format!("sentinel-max-{}", std::process::id()));
    fs::create_dir_all(&dir).unwrap();
    
    // 500 bytes - sollte gescannt werden
    fs::write(dir.join("small.txt"), vec![b'a'; 500]).unwrap();
    // 2000 bytes - sollte übersprungen werden (max_bytes=1024)
    fs::write(dir.join("large.txt"), vec![b'b'; 2000]).unwrap();
    
    let r = scanner::scan(&dir, 1024);
    fs::remove_dir_all(&dir).unwrap();
    
    assert_eq!(r.files_scanned, 1);
    assert_eq!(r.skipped.len(), 1);
    assert!(r.skipped[0].contains("large.txt"));
    assert!(r.skipped[0].contains("too large"));
}

// ===== Report Masking =====

#[test]
fn report_json_masks_all_values() {
    let hits = find_in_line("DE89370400440532013000 86095742719 test@mail.de");
    let json = report::json(&hits).unwrap();
    
    // Rohwerte dürfen nicht im JSON auftauchen
    assert!(!json.contains("370400440532"));
    assert!(!json.contains("86095742719"));
    assert!(!json.contains("test@mail.de"));
    
    // Aber Typen und Positionen schon
    assert!(json.contains("Iban"));
    assert!(json.contains("SteuerId"));
    assert!(json.contains("Email"));
    assert!(json.contains("masked_value"));
}

#[test]
fn report_csv_masks_all_values() {
    let hits = find_in_line("DE89370400440532013000 86095742719 test@mail.de");
    let csv = report::csv(&hits).unwrap();
    
    assert!(!csv.contains("370400440532"));
    assert!(!csv.contains("86095742719"));
    assert!(!csv.contains("test@mail.de"));
    assert!(csv.contains("Iban"));
    assert!(csv.contains("SteuerId"));
    assert!(csv.contains("Email"));
}
