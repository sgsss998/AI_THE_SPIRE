#include <stdexcept>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"

using namespace sts;

PYBIND11_MODULE(_r7_deep_surrounded_pair,module) {
    module.def("facing",[](const env::Env &e){
        if(!e.inBattle || e.done() || !e.bc.player.hasStatus<PlayerStatus::SURROUNDED>())return 0;
        const auto &pack=e.bc.monsters;
        if(pack.monsterCount!=2 || pack.arr[0].id!=MonsterId::SPIRE_SHIELD || pack.arr[1].id!=MonsterId::SPIRE_SPEAR)
            throw std::invalid_argument("Unexpected surrounded encounter");
        return 1+int(e.bc.player.lastTargetedMonster);
    });
    module.def("conditional_player",[](env::Env &e){
        if(!e.inBattle || e.done() || !e.bc.player.hasStatus<PlayerStatus::SURROUNDED>())
            throw std::invalid_argument("Expected a fresh pincer fight");
        e.bc.player.buff<PlayerStatus::INTANGIBLE>(1);
        e.bc.player.buff<PlayerStatus::STRENGTH>(-6);
    });
    module.def("paired",[](env::Env &e,int facing,bool intangible){
        if(!e.inBattle || e.done() || !e.bc.player.hasStatus<PlayerStatus::SURROUNDED>() ||
                e.bc.monsters.arr[0].id!=MonsterId::SPIRE_SHIELD || e.bc.monsters.arr[1].id!=MonsterId::SPIRE_SPEAR ||
                (facing!=0 && facing!=1))throw std::invalid_argument("Expected living Shield and Spear");
        e.bc.player.lastTargetedMonster=facing;
        if(intangible)e.bc.player.buff<PlayerStatus::INTANGIBLE>(1);
    });
}
