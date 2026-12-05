use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;


mod pass_audit;
mod pass_generator;


#[pymodule]
mod onyx_core {
    use super::*;

    #[pyfunction]
    #[pyo3(signature = (length=16, easy_to_use=false))]
    fn generate_password(length: usize, easy_to_use: bool) -> PyResult<String>{
        let config = pass_generator::GeneratorConfig {
            length,
            easy_to_use,
            ..Default::default()
        };
        pass_generator::generate_password(&config).map_err(|err| PyValueError::new_err(format!("{err:?}")))
    }
}
