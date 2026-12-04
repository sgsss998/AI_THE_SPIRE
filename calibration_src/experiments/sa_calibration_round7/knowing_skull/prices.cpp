#include <array>
#include <stdexcept>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"

PYBIND11_MODULE(_r7_skull_prices, m) {
    m.def("read", [](const sts::env::Env& env, int step) {
        const auto& game=env.gc;
        if (env.steps!=step || env.done() || env.inBattle || game.screenState!=sts::ScreenState::EVENT_SCREEN
                || game.curEvent!=sts::Event::KNOWING_SKULL) throw std::invalid_argument("Not the live skull event");
        return std::array<int,4>{game.info.hpAmount0, game.info.hpAmount1, game.info.hpAmount2, 6};
    });
}
