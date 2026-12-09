#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_dying_actor_block,m){
    m.def("finish",[](env::Env &env,int revision,const std::vector<std::array<int,4>>& rows){
        if(!env.inBattle || env.done() || revision!=env.steps || rows.empty() || !env.bc.monsters.monstersAlive)return false;
        int prior=-1;
        for(auto r:rows){
            const int j=r[0];if(j<=prior || j<0 || j>=env.bc.monsters.monsterCount || r[3]<=0)return false;
            prior=j;const auto &actor=env.bc.monsters.arr[j];
            if(actor.idx!=j || int(actor.id)+1!=r[1] || actor.maxHp!=r[2] || actor.curHp!=0 ||
               actor.halfDead || actor.isAlive() || actor.block!=r[3])return false;
        }
        for(auto r:rows)env.bc.monsters.arr[r[0]].block=0;
        return true;
    });
}
