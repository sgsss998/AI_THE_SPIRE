#include <pybind11/pybind11.h>
#include "env/Env.h"

using namespace sts;
namespace py = pybind11;

PYBIND11_MODULE(_r7_forethought_single, m) {
    m.def("prepare", [](env::Env& e, int step, int slot) {
        if (!e.inBattle || e.done() || e.steps != step || e.bc.inputState != InputState::PLAYER_NORMAL ||
            slot < 0 || slot >= e.bc.cards.cardsInHand || e.bc.cards.cardsInHand < 3 || !e.multiSel.empty())
            return false;
        const auto& card = e.bc.cards.hand[slot];
        auto& selection = e.bc.cardSelectInfo;
        if (card.id != CardId::FORETHOUGHT || card.upgraded || selection.pickCount != 99)
            return false;
        // The non-upgraded effect leaves the count from the prior selection in this field.
        // Its retail screen requires exactly one card, regardless of that prior count.
        selection.pickCount = 1;
        return true;
    });
}
