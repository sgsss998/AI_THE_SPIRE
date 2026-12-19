#include <array>
#include <vector>
#include <stdexcept>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"

namespace py=pybind11;

std::array<int,7> identity(const sts::CardInstance& card) {
    return {static_cast<int>(card.id)+1, card.uniqueId, card.upgraded, card.cost, card.costForTurn,
            card.freeToPlayOnce, card.specialData};
}

PYBIND11_MODULE(_r7_setup_edge_witness,module) {
    module.def("cards",[](const sts::env::Env& env,int step) {
        if(!env.inBattle || env.steps!=step)throw std::invalid_argument("Expected the recorded battle decision");
        const auto& cm=env.bc.cards;
        std::vector<std::array<int,7>> hand,draw;
        for(int i=0;i<cm.cardsInHand;++i)hand.push_back(identity(cm.hand[i]));
        for(const auto& card:cm.drawPile)draw.push_back(identity(card));
        return py::make_tuple(hand,draw);
    });
}
