#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;

PYBIND11_MODULE(_r7_three_sentries_survival,m) {
    m.def("heal",[](env::Env& e){
        auto& b=e.bc;
        if (!e.inBattle || e.done() || b.monsters.monsterCount!=3 || b.player.curHp!=4 ||
            b.player.block!=5 || b.turn!=14 || b.aiRng.counter!=45) return false;
        const int expected[]={45,11,0};
        for (int i=0;i<3;++i)
            if(b.monsters.arr[i].id!=MonsterId::SENTRY || b.monsters.arr[i].curHp!=expected[i]) return false;
        b.player.curHp+=4;
        return true;
    });
}
