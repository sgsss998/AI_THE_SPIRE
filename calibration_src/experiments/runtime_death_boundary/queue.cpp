// Only verify the current two public opponents and whether automated battle work has finished.
#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
using namespace sts::env;
namespace py = pybind11;
PYBIND11_MODULE(_settled_death_queue, m) {
    m.def("allows_projection", [](const Env& e, int steps) {
        const auto& b = e.bc;
        if (e.steps != steps || !e.inBattle || b.inputState != InputState::PLAYER_NORMAL
                || b.outcome != Outcome::UNDECIDED || b.isBattleOver || b.endTurnQueued
                || b.turnHasEnded || b.actionQueue.size || b.cardQueue.size
                || b.monsters.monsterCount != 2 || b.monsters.gameCount != 2
                || b.monsters.gameSlot[0] != 0 || b.monsters.gameSlot[1] != 1) return false;
        const auto& dead = b.monsters.arr[0]; const auto& living = b.monsters.arr[1];
        if (dead.id != MonsterId::ACID_SLIME_S || living.id != MonsterId::SPIKE_SLIME_M
                || dead.curHp != 0 || dead.isTargetable() || dead.halfDead || dead.isEscaping()
                || dead.doesEscapeNext() || dead.strength || dead.getStatus<MS::WEAK>() != 1
                || living.curHp <= 0 || !living.isTargetable() || living.halfDead
                || living.isEscaping() || living.doesEscapeNext()) return false;
        for (int k=static_cast<int>(MS::ARTIFACT); k<N_MONSTER_STATUS; ++k) {
            const auto status=static_cast<MS>(k);
            if (status!=MS::WEAK && dead.hasStatusInternal(status)) return false;
        }
        return true;
    });
}
