#include <pybind11/pybind11.h>
#include "env/Env.h"

using namespace sts;
using namespace sts::env;

PYBIND11_MODULE(_r7_settled_smoke, module) {
    module.def("cleared", [](const Env &env, int step) {
        return env.steps == step && !env.done() && !env.inBattle &&
            env.gc.screenState == ScreenState::REWARDS &&
            (env.gc.curRoom == Room::MONSTER || env.gc.curRoom == Room::ELITE) &&
            env.gc.info.smoked && env.bc.smoked && env.bc.outcome == Outcome::PLAYER_VICTORY;
    });
}
