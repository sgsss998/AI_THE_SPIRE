#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_three_keys_cultist_counters,m){
    m.def("read",[](const env::Env& e){
        if(!e.inBattle)throw std::invalid_argument("A live combat turn is required");
        const auto& p=e.bc.player;
        return std::make_tuple(p.cardsDiscardedThisTurn,p.attacksPlayedThisTurn,p.cardsPlayedThisTurn);
    });
}
