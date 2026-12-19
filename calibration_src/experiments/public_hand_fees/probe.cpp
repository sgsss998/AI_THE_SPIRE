// Read only the public icon on an ordinary hand. No cost components or cause flags cross the binding.
#include <pybind11/pybind11.h>
#include "icon.h"

namespace py = pybind11;
using namespace sts;
using namespace sts::env;

PYBIND11_MODULE(_ordinary_hand_icons, module) {
    module.def("faces", [](const Env& env, int expectedStep) {
        if (env.steps != expectedStep || !env.inBattle || env.done() ||
            env.bc.inputState != InputState::PLAYER_NORMAL ||
            env.bc.cards.cardsInHand < 0 || env.bc.cards.cardsInHand > 10)
            throw std::invalid_argument("Expected the same ordinary combat decision");
        py::list rows;
        for (int slot=0; slot<env.bc.cards.cardsInHand; ++slot) {
            const auto& card=env.bc.cards.hand[slot];
            const auto icon=visible_hand_fee::icon(card,env.bc);
            py::object text=py::none();
            if (icon) text=py::str(*icon == -1 ? "X" : std::to_string(*icon));
            rows.append(py::make_tuple(static_cast<int>(card.id)+1, card.upgraded, text));
        }
        return rows;
    });
}
