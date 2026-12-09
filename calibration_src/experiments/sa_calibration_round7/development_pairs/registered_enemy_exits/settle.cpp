#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
namespace py=pybind11;
PYBIND11_MODULE(_registered_louse_exits,m) {
    m.def("restore_curl_on_dead",[](env::Env &env,const std::vector<std::array<int,5>> &expected) {
        if(!env.inBattle || env.done() || env.bc.monsters.monstersAlive<1 || env.bc.monsters.monsterCount>5 || expected.empty())return false;
        auto &group=env.bc.monsters;
        for(auto row:expected){
            const int slot=row[0];if(slot<0 || slot>=group.monsterCount)return false;
            const auto &m=group.arr[slot];
            if ((m.id!=MonsterId::GREEN_LOUSE && m.id!=MonsterId::RED_LOUSE) || static_cast<int>(m.id)+1!=row[1] || m.idx!=slot ||
                m.maxHp!=row[2] || row[3]<=0 || m.curHp!=0 || m.isAlive() || m.halfDead || m.block!=row[4] ||
                row[4]!=row[3] || m.hasStatus<MonsterStatus::CURL_UP>())return false;
        }
        for(auto row:expected){
            auto &m=group.arr[row[0]];m.block=0;
            // The public decision uses the settled original frame after the death animation.
        }
        return true;
    });
}
