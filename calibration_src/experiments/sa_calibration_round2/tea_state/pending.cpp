#include <stdexcept>
#include <pybind11/pybind11.h>
#include "env/Env.h"

PYBIND11_MODULE(_sa_r2_tea_pending, module) {
    module.def("pending", [](const sts::env::Env& env, int expected_step) {
        if (env.steps != expected_step)
            throw std::invalid_argument("Tea Set observation is from a different step");
        // At combat entry the engine has already granted the two energy. The
        // private flag can remain set until combat exit and is not a future bonus.
        return !env.done() && !env.inBattle && env.gc.hasRelic(sts::RelicId::ANCIENT_TEA_SET)
               && env.gc.teaSetCharged;
    });
}
