#include <algorithm>
#include <array>
#include <numeric>
#include <stdexcept>
#include <vector>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"

using namespace sts;
namespace py = pybind11;
using Identity = std::array<int, 7>;

static Identity describe(const CardInstance& card) {
    return {static_cast<int>(card.id)+1, card.uniqueId, card.upgraded,
        card.cost, card.costForTurn, card.freeToPlayOnce, card.specialData};
}

PYBIND11_MODULE(_r7_remaining_choices, m) {
    m.def("cards", [](const env::Env& e, int steps) {
        if (!e.inBattle || e.steps != steps) throw std::invalid_argument("Battle state has changed");
        const auto& cards=e.bc.cards;
        std::vector<Identity> hand, discard, draw, nightmares;
        std::vector<int> amounts;
        for (int i=0;i<cards.cardsInHand;++i) hand.push_back(describe(cards.hand[i]));
        for (const auto& card:cards.discardPile) discard.push_back(describe(card));
        for (const auto& card:cards.drawPile) draw.push_back(describe(card));
        for (const auto& pending:e.bc.nightmares) {nightmares.push_back(describe(pending.first)); amounts.push_back(pending.second);}
        return py::make_tuple(hand,discard,draw,nightmares,amounts);
    });
    m.def("hand", [](env::Env& e, int steps, int task, const std::vector<int>& order) {
        if (!e.inBattle || e.done() || e.steps!=steps || e.bc.inputState!=InputState::CARD_SELECT ||
            int(e.bc.cardSelectInfo.cardSelectTask)!=task || (task!=int(CardSelectTask::NIGHTMARE) && task!=int(CardSelectTask::FORETHOUGHT)) ||
            (e.bc.cardSelectInfo.pickCount!=1 && e.bc.cardSelectInfo.pickCount!=0) || !e.multiSel.empty()) throw std::invalid_argument("Invalid hand decision");
        int n=e.bc.cards.cardsInHand;
        if (n<2 || n>10 || int(order.size())!=n) throw std::invalid_argument("Invalid hand size");
        std::vector<int> want(n); std::iota(want.begin(),want.end(),0);
        auto check=order; std::sort(check.begin(),check.end());
        if (check!=want || !e.isValid(env::ACT_CHOOSE+order.back()) || !e.isValid(env::ACT_CHOOSE+n-1)) throw std::invalid_argument("Invalid card occurrence");
        auto& hand=e.bc.cards.hand;
        std::array<CardInstance,10> copy{};
        for(int j=0;j<n;++j) copy[j]=hand[order[j]];
        std::copy_n(copy.begin(),n,hand.begin());
        if(!e.step(env::ACT_CHOOSE+n-1) || e.steps!=steps+1) throw std::runtime_error("Hand selection was not consumed once");
    });
}
