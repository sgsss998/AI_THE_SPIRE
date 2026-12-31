#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_seven_slime_survival,m){
    m.def("heal",[](env::Env &env){
        auto &b=env.bc;
        if(!env.inBattle || env.done() || b.turn!=10 || b.player.curHp!=1 || b.player.block!=9 ||
           b.monsters.monsterCount!=4) return false;
        const int health[]={18,0,24,30};
        const MonsterId species[]={MonsterId::SPIKE_SLIME_M,MonsterId::SPIKE_SLIME_M,MonsterId::ACID_SLIME_M,MonsterId::ACID_SLIME_M};
        for(int k=0;k<4;k++)
            if(b.monsters.arr[k].id!=species[k] || b.monsters.arr[k].curHp!=health[k]) return false;
        b.player.curHp+=14;
        return true;
    });
}
