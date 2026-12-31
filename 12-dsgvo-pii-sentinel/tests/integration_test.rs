// All values below are public test numbers, not real people's data.
use dsgvo_pii_sentinel::{models::Kind, patterns::find_in_line, report, scanner};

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
    std::fs::create_dir_all(&dir).unwrap();
    let mut bytes = vec![0xFF, 0xFE];
    for u in "DE89370400440532013000".encode_utf16() {
        bytes.extend(u.to_le_bytes());
    }
    std::fs::write(dir.join("a.txt"), bytes).unwrap();
    let r = scanner::scan(&dir, 1024);
    std::fs::remove_dir_all(&dir).unwrap();
    assert_eq!(r.findings.len(), 1);
    assert!(!report::json(&r.findings).unwrap().contains("370400440532"));
}
