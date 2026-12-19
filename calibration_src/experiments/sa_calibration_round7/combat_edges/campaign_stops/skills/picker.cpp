#include <algorithm>
#include <array>
#include <numeric>
#include <stdexcept>
#include <vector>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
namespace py=pybind11;

PYBIND11_MODULE(_r7_skill_pickers,m) {
    m.def("grid",[](const env::Env &e,int step) {
        if (!e.inBattle || e.done() || e.steps!=step || e.bc.inputState!=InputState::CARD_SELECT ||
            e.bc.cardSelectInfo.cardSelectTask!=CardSelectTask::SECRET_TECHNIQUE)
            throw std::invalid_argument("Expected the same Secret Technique grid");
        int slots[CardManager::MAX_GROUP_SIZE];int n=e.bc.drawGridOrder(slots);
        return std::vector<int>(slots,slots+n);
    });
    m.def("top",[](env::Env &e,int step,const std::vector<int> &order) {
        auto& cm=e.bc.cards;int n=cm.cardsInHand;
        if (!e.inBattle || e.done() || e.steps!=step || e.bc.inputState!=InputState::CARD_SELECT ||
            e.bc.cardSelectInfo.cardSelectTask!=CardSelectTask::WARCRY || !e.multiSel.empty() ||
            n<2 || n>10 || int(order.size())!=n) throw std::invalid_argument("Expected an open put-on-top hand selection");
        std::vector<int> expected(n);std::iota(expected.begin(),expected.end(),0);
        auto cmp=order;std::sort(cmp.begin(),cmp.end());
        if (cmp!=expected || !e.isValid(env::ACT_CHOOSE+order.back()) || !e.isValid(env::ACT_CHOOSE+n-1))
            throw std::invalid_argument("Invalid physical choice");
        std::array<CardInstance,10> copy{};
        for(int i=0;i<n;++i) copy[i]=cm.hand[order[i]];
        std::copy_n(copy.begin(),n,cm.hand.begin());
        if(!e.step(env::ACT_CHOOSE+n-1) || e.steps!=step+1)throw std::runtime_error("Put-on-top choice did not advance once");
    });
}
