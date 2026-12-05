#[derive(Debug)]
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
