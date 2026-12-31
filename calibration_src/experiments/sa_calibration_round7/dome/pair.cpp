#include <stdexcept>
#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;

PYBIND11_MODULE(_r7_dome_pair, module) {
    module.def("prepare", [](env::Env &game, int roll) {
        auto &battle = game.bc;
        if (!game.inBattle || game.done() || !battle.player.hasRelic<RelicId::RUNIC_DOME>()
                || battle.ascension!=20 || battle.monsters.monsterCount!=2 || roll<0 || roll>=100)
            throw std::invalid_argument("Expected the first battle with Runic Dome");
        auto &actor = battle.monsters.arr[1];
        if (actor.id!=MonsterId::SPIKE_SLIME_M || actor.curHp!=actor.maxHp || actor.moveHistory[1]!=MMID::INVALID)
            throw std::invalid_argument("Expected a medium spike slime choosing its first action");
        // Reset the pending decision only. This actor had no prior turn.
        actor.moveHistory[0] = MMID::INVALID;
        auto info = actor.miscInfo;
        auto move = actor.getMoveForRoll(battle, info, roll);
        actor.miscInfo = info;
        actor.setMove(move);
        return int(move);
    });
}
