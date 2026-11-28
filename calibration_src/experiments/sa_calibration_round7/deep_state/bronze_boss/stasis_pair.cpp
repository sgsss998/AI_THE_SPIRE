#include <algorithm>
#include <stdexcept>
#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_bronze_stasis_pair,m) {
    m.def("prepare",[](env::Env& env,bool exchange){
        auto& b=env.bc;
        if(!env.inBattle || env.done() || b.monsters.monsterCount!=3 || b.monsters.arr[1].id!=MonsterId::BRONZE_AUTOMATON)
            throw std::invalid_argument("Only prepare a live Automaton fixture");
        for(int j=0;j<2;j++) {
            const auto& m=b.monsters.arr[2*j];
            if(m.id!=MonsterId::BRONZE_ORB || m.isDeadOrEscaped() || !m.hasStatus<MonsterStatus::STASIS>() ||
                    b.cards.stasisCards[j].id==CardId::INVALID)throw std::invalid_argument("Expected two living Stasis orbs");
        }
        if(b.cards.stasisCards[0].id==b.cards.stasisCards[1].id || b.monsters.arr[2].curHp < 9)
            throw std::invalid_argument("Need two different cards and a live target");
        // Same combat threshold in both fixtures. Only the association of captive cards differs.
        b.monsters.arr[2].curHp=9;
        if(exchange)std::swap(b.cards.stasisCards[0],b.cards.stasisCards[1]);
    });
}
