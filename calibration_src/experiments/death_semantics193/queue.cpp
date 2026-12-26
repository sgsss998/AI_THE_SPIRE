// Read only the game instance which issued this decision. Preserve the combat action queue.
#include <pybind11/pybind11.h>
#include "env/Env.h"

using namespace sts;
using namespace sts::env;

namespace {
bool louse(MonsterId id) {
    return id == MonsterId::GREEN_LOUSE || id == MonsterId::RED_LOUSE;
}
bool slime(MonsterId id) {
    return id == MonsterId::SPIKE_SLIME_S || id == MonsterId::ACID_SLIME_S
        || id == MonsterId::SPIKE_SLIME_M || id == MonsterId::ACID_SLIME_M;
}
}

PYBIND11_MODULE(_death_semantics_queue, m) {
    m.def("boundary", [](const Env& game, int steps, int slot, int first, int second,
                         int hp0, int hp1, int max0, int max1, int poison, int strength, int weak) {
        const auto& b = game.bc;
        const auto& g = b.monsters;
        if (game.steps != steps || !game.inBattle || b.outcome != Outcome::UNDECIDED
            || b.isBattleOver || b.endTurnQueued || b.turnHasEnded || b.cardQueue.size != 0
            || slot < 0 || slot > 1 || g.monsterCount != 2 || g.gameCount != 2 || g.monstersAlive != 1
            || g.gameSlot[0] != 0 || g.gameSlot[1] != 1) return 0;
        const auto& a = g.arr[0];
        const auto& z = g.arr[1];
        const auto& dead = g.arr[slot];
        const auto& alive = g.arr[1-slot];
        if (int(a.id) + 1 != first || int(z.id) + 1 != second || a.curHp != hp0 || z.curHp != hp1
            || a.maxHp != max0 || z.maxHp != max1 || !((louse(a.id) && louse(z.id)) || (slime(a.id) && slime(z.id)))
            || dead.curHp != 0 || dead.halfDead || dead.isTargetable() || dead.isEscaping() || dead.doesEscapeNext()
            || alive.curHp <= 0 || !alive.isTargetable() || alive.halfDead || alive.isEscaping() || alive.doesEscapeNext()
            || dead.strength != strength || dead.getStatusInternal(MS::WEAK) != weak || dead.getStatusInternal(MS::POISON) != poison
            || b.player.hasRelic<RelicId::THE_SPECIMEN>() || b.player.hasRelic<RelicId::GREMLIN_HORN>()) return 0;
        for (int i = int(MS::ARTIFACT); i < N_MONSTER_STATUS; ++i) {
            auto s = static_cast<MS>(i);
            if (s != MS::WEAK && s != MS::STRENGTH && s != MS::POISON && dead.hasStatusInternal(s)) return 0;
        }
        if (b.inputState == InputState::PLAYER_NORMAL && b.actionQueue.size == 0) return 1;
        if (b.inputState == InputState::CARD_SELECT && b.cardSelectInfo.cardSelectTask == CardSelectTask::DISCARD
            && b.cardSelectInfo.pickCount == 1 && !b.cardSelectInfo.canPickZero && !b.cardSelectInfo.canPickAnyNumber) return 2;
        return 0;
    });
}
