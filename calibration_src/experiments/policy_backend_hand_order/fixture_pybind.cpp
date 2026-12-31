// Test-only. Initialize the same Env that Python subsequently steps through sts_env.
#include <pybind11/pybind11.h>
#define main hand_probe_fixture_original_main
#include "driver.cpp"
#undef main

PYBIND11_MODULE(_fixture_setup, m) {
    m.def("make_env", [](const std::string &request) {
        Driver driver;
        driver.reset(json::parse(request));
        return std::move(driver.env);
    });
}
