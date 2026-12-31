#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
#include <stdexcept>
using namespace sts;
namespace py=pybind11;
PYBIND11_MODULE(_r7_looter_terminal_witness,m){
    m.def("read",[](const env::Env& e){
        const auto &b=e.bc;const auto &enemy=b.monsters.arr[0];
        if(b.monsters.monsterCount!=1 || enemy.id!=MonsterId::LOOTER)throw std::invalid_argument("Expected lone Looter");
        py::dict data;
        data["hp"]=b.player.curHp;data["block"]=b.player.block;data["gold"]=b.player.gold;data["map_gold"]=e.gc.gold;data["poison"]=enemy.getStatus<MS::POISON>();
        data["turn"]=b.turn;data["enemy_hp"]=enemy.curHp;data["enemy_block"]=enemy.block;
        data["move"]=monsterMoveStrings[int(enemy.moveHistory[0])];data["last"]=monsterMoveStrings[int(enemy.moveHistory[1])];
        data["ai"]=py::make_tuple(static_cast<uint64_t>(b.aiRng.seed0),static_cast<uint64_t>(b.aiRng.seed1),b.aiRng.counter);
        data["queued"]=b.actionQueue.size;data["outcome"]=int(b.outcome);
        return data;
    });
    m.def("one_extra_hp",[](env::Env &e){
        if(!e.inBattle || e.bc.monsters.monsterCount!=1 || e.bc.monsters.arr[0].id!=MonsterId::LOOTER ||
           e.bc.player.curHp!=1 || e.bc.player.block!=10)throw std::invalid_argument("Different counterfactual source boundary");
        ++e.bc.player.curHp;
    });
}
