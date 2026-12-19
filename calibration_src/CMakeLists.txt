cmake_minimum_required(VERSION 3.19)
project(silent_environment_probe LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
# Keep the pinned base and record local observation overlays in SOURCES.json.
# The single-header JSON fallback uses the exact upstream submodule commit.
include_directories("${CMAKE_CURRENT_SOURCE_DIR}/vendor/json_include")
set(STS_PYTHON OFF CACHE BOOL "Build our portable binding below" FORCE)
add_subdirectory(vendor/sts_lightspeed upstream)
find_package(Python COMPONENTS Interpreter Development.Module REQUIRED)
find_package(pybind11 CONFIG REQUIRED)
pybind11_add_module(sts_env vendor/sts_lightspeed/bindings/sts_env.cpp)
target_link_libraries(sts_env PRIVATE sts_core)
# AppleClang has no bundled OpenMP. A single-thread build is sufficient for
# correctness checks; throughput reports must state that parallelism is disabled.
target_compile_options(sts_env PRIVATE -Wno-unknown-pragmas)
add_executable(observation_counterexamples cpp/observation_counterexamples.cpp)
target_link_libraries(observation_counterexamples PRIVATE sts_core)
pybind11_add_module(sts_public_probe cpp/public_probe.cpp)
target_link_libraries(sts_public_probe PRIVATE sts_core)
