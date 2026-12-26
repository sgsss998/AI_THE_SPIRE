#include <pybind11/pybind11.h>
#include <stdexcept>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_panache_controlled_pair,m) {
    m.def("set_count",[](env::Env &env, int steps, int value) {
        if(env.steps!=steps || !env.inBattle || env.gc.floorNum!=48 || !env.bc.player.hasStatus<PlayerStatus::PANACHE>()
                || value<1 || value>5) throw std::invalid_argument("Requires a controlled active Panache case");
        env.bc.player.panacheCounter=value;
    });
}
