#include <stdexcept>
#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;

// Controlled reproducer: edit only the previous move before an ordinary simulator frame is captured.
PYBIND11_MODULE(_r7_shape_history_pair,m) {
    m.def("set_previous_slam",[](env::Env& e,int i,bool previous) {
        if(!e.inBattle || e.done() || i<0 || i>=e.bc.monsters.monsterCount)throw std::invalid_argument("Missing combat actor");
        auto& foe=e.bc.monsters.arr[i];
        if(foe.id!=MonsterId::EXPLODER || foe.curHp<=0 || foe.moveHistory[0]!=MMID::EXPLODER_SLAM)
            throw std::invalid_argument("Expected a living Exploder about to slam");
        foe.moveHistory[1]=previous ? MMID::EXPLODER_SLAM : MMID::INVALID;
    });
}
