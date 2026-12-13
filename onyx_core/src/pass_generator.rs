use rand::rngs::OsRng;
use rand::RngCore;

const LOWER_ALL: &[u8] = b"abcdefghijklmnopqrstuvwxyz";
const UPPER_ALL: &[u8] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZ";
const DIGITS_ALL: &[u8] = b"0123456789";
const SYMBOLS_ALL: &[u8] = b"!@#$%^&*()-_=+[]{};:,.?/";#

const LOWER_EASY: &[u8] = b"abcdefghijkmnpqrstuvwxyz";
const UPPER_EASY: &[u8] = b"ABCDEFGHJKLMNPQRSTUVWXYZ";
const DIGITS_EASY: &[u8] = b"23456789";
const SYMBOLS_EASY: &[u8] = b"!@#$%^&*-_=+?";


[derive(Debug)]
pub enum GeneratorError{
    InvalidLength(usize),
    EmptyCharset,
}
pub struct GeneratorConfig {
    pub length: usize,
    pub use_lower: bool,
    pub use_upper: bool,
    pub use_digits: bool,
    pub use_symbols: bool,
    pub easy_to_use: bool,
}

impl Default for GeneratorConfig {
    fn default() -> Self {
        Self {
            length: 16,
            use_lower: true,
            use_upper: true,
            use_digits: true,
            use_symbols: true,
            easy_to_use: true,
        }
    }
}


fn random_index(rng: &mut OsRng, upper_bound: usize) -> usize {
    debug_assert!(upper_bound > 0);
    let max_valid = (u64::MAX / upper_bound as u64) * (upper_bound as u64);
    loop {
        let val = rng.next_u64();
        if val < max_valid {
            return (val % upper_bound as u64) as usize;
        }
    }
}

fn fisher_yates_shuffle(buf: &mut [u8], rng: &mut OsRng) {
    if buf.len() <= 1 {
        return;
    }
    for i in (1..buf.len()).rev() {
        let j = random_index(rng, i + 1);
        buf.swap(i, j);
    }
}

pub fn generate_password(cfg: GeneratorConfig) -> Result<String, String> {
    if cfg.length < 4 {
        return Err("Długość hasła musi wynosić co najmniej 4 znaki.".to_string());
    }
    if cfg.length > 256 {
        return Err("Maksymalna długość hasła to 256 znaków.".to_string());
    }

    let mut active_pools: Vec<&[u8]> = Vec::new();
    if cfg.use_lowercase {
        active_pools.push(if cfg.easy_to_use { LOWER_EASY } else { LOWER_ALL });
    }
    if cfg.use_uppercase {
        active_pools.push(if cfg.easy_to_use { UPPER_EASY } else { UPPER_ALL });
    }
    if cfg.use_digits {
        active_pools.push(if cfg.easy_to_use { DIGITS_EASY } else { DIGITS_ALL });
    }
    if cfg.use_symbols {
        active_pools.push(if cfg.easy_to_use { SYMBOLS_EASY } else { SYMBOLS_ALL });
    }

    if active_pools.is_empty() {
        return Err("Musisz wybrać co najmniej jedną kategorię znaków.".to_string());
    }
    if cfg.length < active_pools.len() {
        return Err(format!(
            "Długość hasła ({}) jest mniejsza niż liczba wybranych kategorii ({}).",
            cfg.length,
            active_pools.len()
        ));
    }

    let mut combined_pool: Vec<u8> = Vec::new();
    for pool in &active_pools {
        combined_pool.extend_from_slice(pool);
    }

    let mut rng = OsRng;
    let mut password_bytes: Vec<u8> = Vec::with_capacity(cfg.length);

    for pool in &active_pools {
        let idx = random_index(&mut rng, pool.len());
        password_bytes.push(pool[idx]);
    }

   
    while password_bytes.len() < cfg.length {
        let idx = random_index(&mut rng, combined_pool.len());
        password_bytes.push(combined_pool[idx]);
    }

    fisher_yates_shuffle(&mut password_bytes, &mut rng);

    String::from_utf8(password_bytes)
        .map_err(|e| format!("Błąd kodowania UTF-8 wygenerowanego hasła: {e}"))
}



#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn generates_requested_length() {
        let pwd = generate_password(GeneratorConfig {
            length: 24,
            ..Default::default()
        })
        .unwrap();
        assert_eq!(pwd.len(), 24);
    }

    #[test]
    fn rejects_too_short_password() {
        let err = generate_password(GeneratorConfig {
            length: 3,
            ..Default::default()
        })
        .unwrap_err();
        assert!(err.contains("co najmniej 4"));
    }

    #[test]
    fn easy_mode_avoids_ambiguous_chars() {
        let pwd = generate_password(GeneratorConfig {
            length: 64,
            easy_to_use: true,
            ..Default::default()
        })
        .unwrap();
        for ch in ['0', 'O', '1', 'l', 'I'] {
            assert!(!pwd.contains(ch), "Znaleziono dwuznaczny znak: {ch}");
        }
    }
}