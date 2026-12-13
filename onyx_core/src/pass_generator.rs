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

pub fn generate_password(config: &GeneratorConfig) -> Result<String, GeneratorError>{
    todo!()
}

