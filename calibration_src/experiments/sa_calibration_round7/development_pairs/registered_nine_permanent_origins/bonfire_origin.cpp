#include <pybind11/pybind11.h>
#include "env/Env.h"

PYBIND11_MODULE(_r7_occupied_bonfire_origin, m) {
    m.def("matches", [](const sts::env::Env& env, int steps) {
        const auto& gc=env.gc;
        return env.steps==steps && !env.inBattle && !env.done() &&
               gc.curEvent==sts::Event::BONFIRE_SPIRITS &&
               gc.screenState==sts::ScreenState::CARD_SELECT &&
               gc.info.selectScreenType==sts::CardSelectScreenType::BONFIRE_SPIRITS;
    });
}
