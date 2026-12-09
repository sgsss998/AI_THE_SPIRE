// Observe the current native model entities and pending work. No seed or sampling-clock lookup.
#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
using namespace sts::env;
bool louse(MonsterId x){return x==MonsterId::RED_LOUSE || x==MonsterId::GREEN_LOUSE;}
PYBIND11_MODULE(_ordinary_death_queue,m){
    m.def("settled",[](const Env& e,int steps,int slot,int first,int second,int hp0,int hp1,int max0,int max1) {
        const auto& b=e.bc;const auto& g=b.monsters;
        if (e.steps!=steps || !e.inBattle || b.inputState!=InputState::PLAYER_NORMAL || b.outcome!=Outcome::UNDECIDED
            || b.isBattleOver || b.endTurnQueued || b.turnHasEnded || b.actionQueue.size || b.cardQueue.size
            || g.monsterCount!=2 || g.gameCount!=2 || g.monstersAlive!=1 || g.gameSlot[0]!=0 || g.gameSlot[1]!=1 || slot<0 || slot>1) return false;
        const auto& a=g.arr[0];const auto& z=g.arr[1];const auto& dead=g.arr[slot];const auto& alive=g.arr[1-slot];
        if (static_cast<int>(a.id)+1!=first || static_cast<int>(z.id)+1!=second || a.curHp!=hp0 || z.curHp!=hp1
            || a.maxHp!=max0 || z.maxHp!=max1 || !(louse(a.id)&&louse(z.id) || a.id==MonsterId::SPIKE_SLIME_S && z.id==MonsterId::ACID_SLIME_M && slot==0)) return false;
        if (dead.curHp!=0 || dead.isTargetable() || dead.halfDead || dead.isEscaping() || dead.doesEscapeNext()
            || dead.strength!=0 || alive.curHp<=0 || !alive.isTargetable() || alive.halfDead || alive.isEscaping() || alive.doesEscapeNext()) return false;
        for (int i=static_cast<int>(MS::ARTIFACT);i<N_MONSTER_STATUS;++i)
            if (dead.hasStatusInternal(static_cast<MS>(i))) return false;
        return true;
    });
}
