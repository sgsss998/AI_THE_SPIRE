#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_turn_spore_control,m){
    m.def("without_spores",[](env::Env &e,int slot,int step,int maximum,int hp,int dose){
        if(!e.inBattle || e.done() || e.steps!=step || slot<0 || slot>=e.bc.monsters.monsterCount)return false;
        auto &target=e.bc.monsters.arr[slot];
        if(target.idx!=slot || target.id!=MonsterId::FUNGI_BEAST || !target.isAlive() || target.halfDead ||
           target.maxHp!=maximum || target.curHp!=hp || hp<=0 || target.getStatus<MS::POISON>()<hp ||
           !target.hasStatus<MS::SPORE_CLOUD>() || target.getStatus<MS::SPORE_CLOUD>()!=dose)return false;
        target.removeStatus<MS::SPORE_CLOUD>();
        return true;
    });
}
