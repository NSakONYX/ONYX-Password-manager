use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;

mod pass_generator;
use pass_generator::{generate_password, GeneratorConfig};
mod pass_audit;

#[pyfunction]
#[pyo3(name = "generate_password")]
#[pyo3(signature = (
    length = 16,
    use_lower = true,
    use_upper = true,
    use_digits = true,
    use_symbols = true,
    easy_to_use = false
))]
fn py_generate_password(
    length: usize,
    use_lower: bool,
    use_upper: bool,
    use_digits: bool,
    use_symbols: bool,
    easy_to_use: bool,
) -> PyResult<String> {
    let cfg = GeneratorConfig {
        length,
        use_lower,
        use_upper,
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

#[pymodule]
fn onyx_core(m: &Bound<'_, PyModule>) -> PyResult<()> {
    // m.add_function(wrap_pyfunction!(pass_gen::generate_password, m)?)?;
    m.add_function(wrap_pyfunction!(pass_audit::audit_vault, m)?)?;
    m.add_class::<pass_audit::AuditResult>()?;
    Ok(())
}