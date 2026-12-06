#include <array>
#include <stdexcept>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"

using namespace sts;

static std::array<std::array<int,6>,5> shape_timers(const env::Env& e,int step) {
    if(e.steps!=step) throw std::invalid_argument("Stale Exploder observation");
    std::array<std::array<int,6>,5> result{};
    if(e.done() || !e.inBattle) return result;
    for(int i=0;i<e.bc.monsters.monsterCount && i<5;++i) {
        const auto& m=e.bc.monsters.arr[i];
        if(m.id!=MonsterId::EXPLODER || m.isDeadOrEscaped() || m.halfDead || m.curHp<=0) continue;
        int turn;
        if(m.moveHistory[0]==MMID::EXPLODER_EXPLODE) turn=1;
        else if(m.moveHistory[0]==MMID::EXPLODER_SLAM && m.moveHistory[1]==MMID::EXPLODER_SLAM) turn=2;
        else if(m.moveHistory[0]==MMID::EXPLODER_SLAM && m.moveHistory[1]==MMID::INVALID) turn=3;
        else throw std::invalid_argument("Unexpected living Exploder move history");
        result[i]={int(m.id)+1,m.curHp,m.maxHp,int(m.moveHistory[0]),int(m.moveHistory[1]),turn};
    }
    return result;
}
PYBIND11_MODULE(_r7_shape_timer,m){m.def("read",&shape_timers);}
