#include <memory>
#include <stdexcept>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
using namespace sts::env;
// Test-only clone of the same signed battle. No fixture operations are part of the public runtime.
PYBIND11_MODULE(_r7_hex_terminal_twins,m){
    m.def("clone",[](const Env& src,int hp,int block){
        if(!src.inBattle || src.done() || src.bc.monsters.monsterCount!=1 || src.bc.monsters.arr[0].id!=MonsterId::HEXAGHOST
           || src.bc.inputState!=InputState::PLAYER_NORMAL || hp<=0 || hp>src.bc.player.maxHp || block<0)
            throw std::invalid_argument("Expected a live original-matched Hexaghost decision");
        auto t=std::make_unique<Env>(src);t->bc.player.curHp=hp;t->gc.curHp=hp;t->bc.player.block=block;
        return t;
    });
    m.def("row",[](const Env& e){
        std::array<float,OBS_SIZE> x{};e.observe(x.data());
        return std::vector<int>{int(x[0]),int(x[900]),int(x[902]),int(x[1000]),int(x[1001]),int(x[1002])};
    });
}
