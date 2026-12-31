#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_three_shapes_settle,m){
    m.def("clear_poison",[](env::Env &e,const std::vector<std::array<int,4>> &expected) {
        if(!e.inBattle||e.done()||e.bc.monsters.monsterCount!=3||e.bc.monsters.monstersAlive!=1||expected.size()!=2)return false;
        for(auto r:expected){
            if(r[0]<0||r[0]>=3||r[3]<1)return false;
            const auto &z=e.bc.monsters.arr[r[0]];
            if(z.idx!=r[0]||int(z.id)+1!=r[1]||z.maxHp!=r[2]||z.curHp||z.block||z.isAlive()||z.halfDead||
               (z.id!=MonsterId::EXPLODER&&z.id!=MonsterId::REPULSOR)||!z.hasStatus<MonsterStatus::POISON>()||z.getStatus<MonsterStatus::POISON>()!=r[3])return false;
        }
        if(expected[0][0]==expected[1][0])return false;
        for(auto r:expected)e.bc.monsters.arr[r[0]].removeStatus<MonsterStatus::POISON>();
        return true;
    });
}
