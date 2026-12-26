// Diagnostic only: read the backing engine without executing or modifying any action.
#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
using namespace sts::env;
namespace py=pybind11;
PYBIND11_MODULE(_review_death_frontier, m) {
    m.def("inspect", [](const Env& e){
        py::dict out; const auto& b=e.bc;const auto& g=b.monsters;
        out["input"]=int(b.inputState);out["queue"]=b.actionQueue.size;out["card_queue"]=b.cardQueue.size;
        out["turn_ended"]=b.turnHasEnded;out["end_queued"]=b.endTurnQueued;out["over"]=b.isBattleOver;
        out["undecided"]=b.outcome==Outcome::UNDECIDED;out["in_battle"]=e.inBattle;out["steps"]=e.steps;
        out["alive"]=g.monstersAlive;out["turn"]=b.turn;
        out["has_horn"]=b.player.hasRelic<RelicId::GREMLIN_HORN>();
        out["has_specimen"]=b.player.hasRelic<RelicId::THE_SPECIMEN>();
        py::list slots;for(int j=0;j<g.gameCount;j++)slots.append(int(g.gameSlot[j]));out["physical_order"]=slots;
        py::list rows;
        for(int j=0;j<g.monsterCount;j++){
            const auto& a=g.arr[j];py::dict row,powers;
            row["id"]=monsterIdStrings[int(a.id)];row["hp"]=a.curHp;row["max"]=a.maxHp;row["block"]=a.block;
            row["half_dead"]=a.halfDead;row["escaping"]=a.isEscaping();row["will_escape"]=a.doesEscapeNext();
            row["targetable"]=a.isTargetable();
            for(int k=int(MS::ARTIFACT);k<N_MONSTER_STATUS;k++){auto st=static_cast<MS>(k);
                if(a.hasStatusInternal(st))powers[monsterStatusEnumStrings[k]]=a.getStatusInternal(st);}
            if(a.strength)powers["STRENGTH"]=a.strength;row["powers"]=powers;rows.append(row);
        }
        out["rows"]=rows;return out;
    });
}
