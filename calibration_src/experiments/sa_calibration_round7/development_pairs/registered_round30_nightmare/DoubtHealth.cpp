#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_doubt_surviving_health,m) {
    m.def("add_eight",[](env::Env& e){
        auto& b=e.bc;
        if (!e.inBattle || e.done() || b.turn!=4 || b.player.curHp!=4 || b.player.block!=14 ||
            b.monsters.monsterCount!=1 || b.monsters.arr[0].id!=MonsterId::CULTIST ||
            b.monsters.arr[0].curHp!=20 || b.player.hasStatus<PS::WEAK>())
            throw std::invalid_argument("Wrong original health control");
        b.player.curHp+=8;
    });
    m.def("weak",[](env::Env& e) {
        auto& p=e.bc.player;
        return p.hasStatus<PS::WEAK>() ? p.getStatus<PS::WEAK>() : 0;
    });
}
