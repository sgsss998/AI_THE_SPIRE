#include <pybind11/pybind11.h>
#include <stdexcept>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_panache_count,m) {
    m.def("read",[](const env::Env &env, int steps) {
        if(env.steps!=steps) throw std::invalid_argument("Stale Panache frame");
        if(!env.inBattle || !env.bc.player.hasStatus<PlayerStatus::PANACHE>()) return 0;
        int value=env.bc.player.panacheCounter;
        if(value<1 || value>5) throw std::runtime_error("Unexpected trigger countdown");
        return value;
    });
}
