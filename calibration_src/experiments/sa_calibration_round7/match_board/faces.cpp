#include "env/Env.h"
#include <array>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

PYBIND11_MODULE(_r7_match_faces, module) {
    module.def("read", [](const sts::env::Env &env, int step) {
        if (env.steps != step || env.inBattle || env.gc.curEvent != sts::Event::MATCH_AND_KEEP ||
            env.gc.screenState != sts::ScreenState::EVENT_SCREEN || env.gc.info.toSelectCards.size() != 12)
            throw std::invalid_argument("Expected the current 12-cell Match and Keep table");
        std::array<int, 24> result{};
        for (int i = 0; i < 12; ++i) {
            const auto &card = env.gc.info.toSelectCards[i].card;
            if (card.id == sts::CardId::INVALID)
                continue;
            result[2*i] = static_cast<int>(card.id) + 1;
            result[2*i+1] = card.upgraded;
        }
        return result;
    });
}
