// A read-only observation of the same simulator instance that issued the decision.
#include <pybind11/pybind11.h>
#include "env/Env.h"

using namespace sts;
using namespace sts::env;

PYBIND11_MODULE(_visible_spore_boundary, module) {
    module.def("settled", [](const Env& env, int steps, int slot, int maxHp, int survivorHp,
                             int survivorMaxHp, int strength, int vulnerable) {
        const auto& b = env.bc;
        const auto& group = b.monsters;
        if (env.steps != steps || !env.inBattle || b.outcome != Outcome::UNDECIDED || b.isBattleOver
            || b.inputState != InputState::PLAYER_NORMAL || b.endTurnQueued || b.turnHasEnded
            || b.actionQueue.size || b.cardQueue.size || group.monstersAlive != 1
            || group.monsterCount != 2 || group.gameCount != 2 || group.gameSlot[0] != 0
            || group.gameSlot[1] != 1 || slot < 0 || slot > 1) return false;
        const auto& dead = group.arr[slot];
        const auto& alive = group.arr[1-slot];
        if (dead.id != MonsterId::FUNGI_BEAST || alive.id != MonsterId::SPIKE_SLIME_M
            || dead.curHp != 0 || dead.maxHp != maxHp || dead.halfDead || dead.isEscaping()
            || dead.doesEscapeNext() || dead.isTargetable() || dead.block != 0
            || !dead.hasStatusInternal(MS::SPORE_CLOUD) || dead.strength != strength
            || !alive.isTargetable() || alive.curHp <= 0 || alive.curHp != survivorHp
            || alive.maxHp != survivorMaxHp || alive.halfDead || alive.isEscaping()
            || alive.doesEscapeNext() || b.player.curHp <= 0 ||
            b.player.getStatus<PS::VULNERABLE>() != vulnerable) return false;
        for (int i = int(MS::ARTIFACT); i < N_MONSTER_STATUS; ++i) {
            const auto status = static_cast<MS>(i);
            if (status != MS::SPORE_CLOUD && status != MS::STRENGTH && dead.hasStatusInternal(status))
                return false;
        }
        return true;
    });
}
