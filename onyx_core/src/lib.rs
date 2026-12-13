use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;

mod pass_generator;
use pass_generator::{generate_password, GeneratorConfig};

#[pyfunction]
#[pyo3(signature = (length=16, use_lowercase=true, use_uppercase=true, use_digits=true, use_symbols=true, easy_to_use=false))]
fn py_generate_password(
    length: usize,
    use_lowercase: bool,
    use_uppercase: bool,
    use_digits: bool,
    use_symbols: bool,
    easy_to_use: bool,
) -> PyResult<String> {
    let cfg = GeneratorConfig {
        length,
        use_lowercase,
        use_uppercase,
        use_digits,
        use_symbols,
        easy_to_use,
    };

    generate_password(cfg).map_err(PyValueError::new_err)
}

#[pymodule]
fn onyx_core(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(py_generate_password, m)?)?;
    Ok(())
}