#include <array>
#include <stdexcept>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"

using namespace sts;

PYBIND11_MODULE(_r7_relic_switches, module) {
    module.def("read", [](const env::Env &env, int step) {
        if (env.steps != step) throw std::invalid_argument("Relic state belongs to another step");
        const auto &gc = env.gc;
        const auto &player = env.bc.player;
        const bool combat = env.inBattle;
        const bool tail = gc.hasRelic(RelicId::LIZARD_TAIL);
        const bool bank = gc.hasRelic(RelicId::MAW_BANK);
        const bool book = gc.hasRelic(RelicId::NECRONOMICON);
        const bool kite = gc.hasRelic(RelicId::HOVERING_KITE);
        bool usedTail = tail && (combat ? !player.hasRelic<RelicId::LIZARD_TAIL>()
                                       : gc.relics.getRelicValue(RelicId::LIZARD_TAIL) == 0);
        return std::array<int,9>{tail,bank,book,kite,usedTail,
            bank && gc.relics.getRelicValue(RelicId::MAW_BANK) != 0,
            book && combat && player.haveUsedNecronomiconThisTurn,
            kite && combat && player.hoveringKiteTriggered,combat};
    });
}
