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

pub fn generate_password(config: &GeneratorConfig) -> Result<String, GeneratorError>{
    todo!()
}

