#include <array>
#include <stdexcept>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"

using sts::Event;
using sts::env::Env;

PYBIND11_MODULE(_sa_round2_event_quotes, module) {
    module.def("read_offer", [](const Env& env, int expected_step, int expected_event) {
        const auto& game = env.gc;
        if (env.steps != expected_step || env.done() || env.inBattle || game.act != 1 ||
            game.ascension != 20 || game.screenState != sts::ScreenState::EVENT_SCREEN ||
            int(game.curEvent) + 1 != expected_event)
            throw std::invalid_argument("Event observation does not match this game decision");
        if (game.curEvent == Event::SCRAP_OOZE) {
            const int failures = game.info.eventData;
            if (failures < 0 || failures > 8)
                throw std::invalid_argument("Invalid number of failed reaches");
            return std::array<int, 3>{5 + failures, 25 + 10 * failures, 0};
        }
        if (game.curEvent == Event::THE_SSSSSERPENT)
            return std::array<int, 3>{0, 0, 150};
        throw std::invalid_argument("Unknown event for this observer");
    });
}
