// Apply the player-visible hand order immediately before the single real SETUP action.
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
#include <algorithm>
#include <array>
#include <numeric>
#include <stdexcept>
#include <vector>

using namespace sts;
using namespace sts::env;

PYBIND11_MODULE(_setup_hand_commit, module) {
    module.def("commit", [](Env &env, int expected_steps, const std::vector<int> &order) {
        const auto n = static_cast<int>(order.size());
        if (env.steps != expected_steps || !env.inBattle || env.done()
            || env.bc.inputState != InputState::CARD_SELECT
            || env.bc.cardSelectInfo.cardSelectTask != CardSelectTask::SETUP
            || env.bc.cardSelectInfo.pickCount != 1 || env.bc.cards.cardsInHand != n
            || n < 2 || n > 10 || !env.multiSel.empty())
            throw std::invalid_argument("SETUP selection changed before confirmation");
        auto actual = order;
        std::sort(actual.begin(), actual.end());
        std::vector<int> expected(n);
        std::iota(expected.begin(), expected.end(), 0);
        if (actual != expected || !env.isValid(ACT_CHOOSE + order.back())
            || !env.isValid(ACT_CHOOSE + n - 1))
            throw std::invalid_argument("Invalid current hand permutation");
        auto &hand = env.bc.cards.hand;
        std::array<CardInstance,10> reordered{};
        for (int i = 0; i < n; ++i) reordered[i] = hand[order[i]];
        std::copy_n(reordered.begin(), n, hand.begin());
        if (!env.step(ACT_CHOOSE + n - 1) || env.steps != expected_steps+1)
            throw std::runtime_error("Unexpected SETUP engine consumption");
    });
}
