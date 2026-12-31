#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_fourth_clear_surrounded,m) {
    m.def("release",[](env::Env& e,int steps,int survivor){
        if(e.steps!=steps || e.done() || !e.inBattle || e.gc.act!=4 || e.bc.monsters.monsterCount!=2 ||
           (survivor!=0 && survivor!=1))throw std::invalid_argument("Wrong fourth-act decision");
        auto& bc=e.bc;
        if(bc.monsters.arr[0].id!=MonsterId::SPIRE_SHIELD || bc.monsters.arr[1].id!=MonsterId::SPIRE_SPEAR ||
           bc.monsters.arr[survivor].curHp<=0 || bc.monsters.arr[survivor].isDeadOrEscaped() ||
           bc.monsters.arr[1-survivor].curHp!=0 || !bc.monsters.arr[1-survivor].isDeadOrEscaped())
            throw std::invalid_argument("The sole survivor must match the original pincer positions");
        if(bc.player.hasStatus<PlayerStatus::SURROUNDED>()){
            bc.player.removeStatus<PlayerStatus::SURROUNDED>();
            bc.player.lastTargetedMonster=survivor;
        }
    });
}
