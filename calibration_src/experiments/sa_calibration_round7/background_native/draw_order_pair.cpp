#include <algorithm>
#include <array>
#include <stdexcept>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"

// A development-only intervention before the first settled combat observation.
PYBIND11_MODULE(_r7_visible_draw_pair, module) {
    module.def("reorder", [](sts::env::Env& game, bool swap) {
        if (!game.inBattle || game.done() || game.gc.floorNum != 1 ||
                game.bc.ascension != 20 || game.bc.inputState != sts::InputState::PLAYER_NORMAL) {
            throw std::invalid_argument("Expected the first live A20 battle decision");
        }
        auto& draw = game.bc.cards.drawPile;
        if (draw.size() < 2) {
            throw std::invalid_argument("At least two draw-pile cards are required");
        }
        const auto different = std::find_if(draw.begin(), draw.end(), [&](const auto& card) {
            return card.id != draw.back().id || card.upgraded != draw.back().upgraded;
        });
        if (different == draw.end()) {
            throw std::invalid_argument("Expected two distinct card faces");
        }
        if (swap) {
            std::iter_swap(different, draw.end() - 1);
        }
        const auto& top = draw.back();
        return std::array<int, 3>{static_cast<int>(top.id) + 1, top.upgraded, top.uniqueId};
    });
}
