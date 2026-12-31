#include <array>
#include <vector>
#include <stdexcept>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"

using namespace sts;
using CardState = std::array<int,7>;

static CardState identity(const CardInstance& c) {
    return {int(c.id)+1,c.uniqueId,c.upgraded,c.cost,c.costForTurn,c.freeToPlayOnce,c.specialData};
}

PYBIND11_MODULE(_r7_single_memory,m) {
    m.def("piles",[](const env::Env& e,int steps) {
        if (!e.inBattle || e.steps!=steps) throw std::invalid_argument("Expected current battle");
        const auto& cards=e.bc.cards;
        std::vector<CardState> hand,discard;
        for (int i=0;i<cards.cardsInHand;++i) hand.push_back(identity(cards.hand[i]));
        for (const auto& c:cards.discardPile) discard.push_back(identity(c));
        return pybind11::make_tuple(hand,discard);
    });
}
