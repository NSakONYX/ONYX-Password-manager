use pyo3::prelude::*;
use std::collections::{HashMap, HashSet};

const KEYBOARD_PATTERNS: &[&str] = &[
    "qwerty",
    "asdfgh",
    "zxcvbn",
    "zaq12wsx",
    "qazwsx",
    "1qaz2wsx",
    "qwertyuiop",
];

const IGNORED_TOKENS: &[&str] = &["com", "pl", "org", "net", "www", "http", "https"];

#[pyclass]
#[derive(Clone)]
pub struct AuditResult {
    #[pyo3(get)]
    pub id: i64,
    #[pyo3(get)]
    pub service: String,
    #[pyo3(get)]
    pub login: String,
    #[pyo3(get)]
    pub effective_bits: f64,
    #[pyo3(get)]
    pub status: String,
    #[pyo3(get)]
    pub reasons: Vec<String>,
}

fn zeroize_string(mut s: String) {
    unsafe {
        s.as_bytes_mut().fill(0);
    }
}

fn normalize_leet(input: &str) -> String {
    input
        .chars()
        .map(|c| match c {
            '@' | '4' => 'a',
            '8' => 'b',
            '3' => 'e',
            '1' | '!' | '|' => 'i',
            '0' => 'o',
            '$' | '5' => 's',
            '7' | '+' => 't',
            other => other.to_ascii_lowercase(),
        })
        .collect()
}

fn extract_context_tokens(service: &str, login: &str) -> Vec<String> {
    let mut tokens = Vec::new();

    for part in service.split(['.', '_', '-', '/', ':', ' ']) {
        let clean = part.trim().to_lowercase();
        if clean.len() >= 3 && !IGNORED_TOKENS.contains(&clean.as_str()) {
            tokens.push(clean);
        }
    }

    let login_local = login.split('@').next().unwrap_or(login);
    for part in login_local.split(['.', '_', '-', ' ']) {
        let clean = part.trim().to_lowercase();
        if clean.len() >= 3 && !tokens.contains(&clean) {
            tokens.push(clean);
        }
    }

    tokens
}

fn analyze_single_password(
    password: &str,
    service: &str,
    login: &str,
    is_reused: bool,
    reused_in: &[String],
) -> (f64, String, Vec<String>) {
    let mut reasons = Vec::new();

    if is_reused {
        reasons.push(format!(
            "Powtórzone hasło (użyte też w: {})",
            reused_in.join(", ")
        ));
    }

    let chars: Vec<char> = password.chars().collect();
    let len = chars.len();
    if len == 0 {
        reasons.push("Puste hasło".to_string());
        return (0.0, "SŁABE".to_string(), reasons);
    }

    // 1. Sprawdzenie 4 klas znaków i wyliczenie puli bazowej
    let mut has_lower = false;
    let mut has_upper = false;
    let mut has_digit = false;
    let mut has_symbol = false;

    for &c in &chars {
        if c.is_lowercase() {
            has_lower = true;
        } else if c.is_uppercase() {
            has_upper = true;
        } else if c.is_ascii_digit() {
            has_digit = true;
        } else if !c.is_whitespace() {
            has_symbol = true;
        }
    }

    let mut pool_size = 0usize;
    let mut missing = Vec::new();

    if has_lower {
        pool_size += 26;
    } else {
        missing.push("małych liter");
    }

    if has_upper {
        pool_size += 26;
    } else {
        missing.push("wielkich liter");
    }

    if has_digit {
        pool_size += 10;
    } else {
        missing.push("cyfr");
    }

    if has_symbol {
        pool_size += 32;
    } else {
        missing.push("znaków specjalnych");
    }

    let has_all_classes = missing.is_empty();
    if !has_all_classes {
        reasons.push(format!("Brakuje: {}", missing.join(", ")));
    }

    let mut bits = (len as f64) * (pool_size.max(1) as f64).log2();

    if len < 10 {
        reasons.push(format!("Krótkie hasło ({} znaków)", len));
    }

    // 2. Kary za małą różnorodność i powtórzenia znaków obok siebie
    let unique_chars: HashSet<char> = chars.iter().copied().collect();
    let uniqueness_ratio = unique_chars.len() as f64 / len as f64;
    if uniqueness_ratio < 0.7 {
        bits *= uniqueness_ratio;
        reasons.push("Mała różnorodność znaków".to_string());
    }

    if chars.windows(3).any(|w| w[0] == w[1] && w[1] == w[2]) {
        bits -= 12.0;
        reasons.push("Powtarzające się znaki obok siebie".to_string());
    }

    // 3. Sekwencje ASCII (np. 123, abcd, 987)
    let has_ascii_seq = chars.windows(3).any(|w| {
        if !w.iter().all(|c| c.is_ascii_alphanumeric()) {
            return false;
        }
        let d1 = (w[1] as i32) - (w[0] as i32);
        let d2 = (w[2] as i32) - (w[1] as i32);
        (d1 == 1 && d2 == 1) || (d1 == -1 && d2 == -1)
    });
    if has_ascii_seq {
        bits -= 12.0;
        reasons.push("Sekwencja znaków (np. '123' lub 'abc')".to_string());
    }

    // 4. Wzorce klawiaturowe i roczniki (1950–2030) w dowolnym miejscu
    let lower_pass = password.to_lowercase();
    if KEYBOARD_PATTERNS.iter().any(|&pat| lower_pass.contains(pat)) {
        bits -= 15.0;
        reasons.push("Wzorzec klawiaturowy (np. 'qwerty')".to_string());
    }

    let has_year = chars.windows(4).any(|w| {
        w.iter().all(|c| c.is_ascii_digit())
            && w.iter()
                .collect::<String>()
                .parse::<u32>()
                .is_ok_and(|y| (1950..=2030).contains(&y))
    });
    if has_year {
        bits -= 10.0;
        reasons.push("Zawiera rok lub datę".to_string());
    }

    // 5. Kontekst (serwis / login wewnątrz hasła, również po leet speak)
    let leet_pass = normalize_leet(password);
    let context_tokens = extract_context_tokens(service, login);
    let has_context = context_tokens
        .iter()
        .any(|tok| lower_pass.contains(tok) || leet_pass.contains(tok));

    if has_context {
        bits -= 30.0;
        reasons.push("Zawiera nazwę serwisu lub login".to_string());
    }

    // 6. Wyzerowanie tymczasowych kopii w pamięci przed wyjściem
    zeroize_string(lower_pass);
    zeroize_string(leet_pass);

    let effective_bits = (bits.max(0.0) * 10.0).round() / 10.0;

    // 7. Klasyfikacja końcowa
    let status = if effective_bits < 40.0 || has_context {
        "SŁABE"
    } else if effective_bits < 60.0 || is_reused || !has_all_classes {
        "ŚREDNIE"
    } else if effective_bits < 80.0 {
        "SILNE"
    } else {
        "BARDZO SILNE"
    };

    (effective_bits, status.to_string(), reasons)
}

/// Przyjmuje listę krotek: (id, service, login, decrypted_password)
#[pyfunction]
pub fn audit_vault(entries: Vec<(i64, String, String, String)>) -> Vec<AuditResult> {
    let mut password_map: HashMap<&str, Vec<usize>> = HashMap::with_capacity(entries.len());
    for (idx, (_, _, _, pwd)) in entries.iter().enumerate() {
        password_map.entry(pwd.as_str()).or_default().push(idx);
    }

    let mut results = Vec::with_capacity(entries.len());

    for (idx, (id, service, login, pwd)) in entries.iter().enumerate() {
        let same_pwd_indices = &password_map[pwd.as_str()];
        let is_reused = same_pwd_indices.len() > 1;

        let reused_in: Vec<String> = if is_reused {
            same_pwd_indices
                .iter()
                .filter(|&&other_idx| other_idx != idx)
                .take(3)
                .map(|&other_idx| entries[other_idx].1.clone())
                .collect()
        } else {
            Vec::new()
        };

        let (effective_bits, status, reasons) =
            analyze_single_password(pwd, service, login, is_reused, &reused_in);

        results.push(AuditResult {
            id: *id,
            service: service.clone(),
            login: login.clone(),
            effective_bits,
            status,
            reasons,
        });
    }

    results
}