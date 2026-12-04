#include <array>
#include <cstdint>
#include <stdexcept>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"

namespace py = pybind11;
using sts::env::Env;

PYBIND11_MODULE(_sa_r1_privileged_top_v1, module) {
    module.def("draw_top", [](const Env& env, std::int64_t step, bool done) -> std::array<int, 3> {
        if (step != env.steps || env.done() != done)
            throw std::invalid_argument("Draw-top observer received a stale engine step or terminal flag");
        if (done || !env.inBattle)
            return {0, 0, 0};
        const auto& pile = env.bc.cards.drawPile;
        if (pile.empty()) return {0, 0, 1};
        const auto& card = pile.back();
        return {static_cast<int>(card.id) + 1, static_cast<int>(card.upgraded), 2};
    });
}
