#include <pybind11/pybind11.h>
#include "env/Env.h"
#include "combat/Actions.h"
#include <cstring>

using namespace sts;

PYBIND11_MODULE(_r7_picker_curl_queue,m) {
    // Only run a copy of a known physical block operation, against an isolated battle.
    m.def("pending_block",[](const env::Env &env,int slot,int amount) {
        if(!env.inBattle || env.done() || amount<=0 || slot<0 || slot>=env.bc.monsters.monsterCount) return false;
        auto const &src=env.bc;
        const auto &target=src.monsters.arr[slot];
        if((target.id!=MonsterId::RED_LOUSE && target.id!=MonsterId::GREEN_LOUSE) ||
           !target.isAlive() || target.idx!=slot || target.hasStatus<MS::CURL_UP>()) return false;
        const auto kind=Actions::MonsterGainBlock(slot,amount);
        auto trial=src;
        int hits=0;
        for(int i=0;i<src.actionQueue.size;++i) {
            auto fn=src.actionQueue.arr[(src.actionQueue.front+i)%src.actionQueue.getCapacity()];
            if(std::strcmp(fn.target_type().name(),kind.actFunc.target_type().name())!=0) continue;
            int before=trial.monsters.arr[slot].block;
            fn(trial);
            if(trial.monsters.arr[slot].block==before+amount) ++hits;
        }
        return hits==1 && trial.monsters.arr[slot].block==target.block+amount;
    });
}
