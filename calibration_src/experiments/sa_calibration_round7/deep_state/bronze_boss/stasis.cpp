#include <array>
#include <stdexcept>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;

static std::array<int,16> capturedCards(const env::Env &env,int steps){
    std::array<int,16> out{};
    if(env.steps!=steps)throw std::invalid_argument("Stale Bronze Orb observation");
    if(!env.inBattle || env.done())return out;
    const auto& battle=env.bc;
    if(battle.monsters.monsterCount!=3 || battle.monsters.arr[1].id!=MonsterId::BRONZE_AUTOMATON)return out;
    for(int j=0;j<2;++j){
        const auto& orb=battle.monsters.arr[2*j];
        if(orb.id!=MonsterId::BRONZE_ORB||orb.isDeadOrEscaped()||!orb.hasStatus<MonsterStatus::STASIS>())continue;
        const auto& card=battle.cards.stasisCards[j];
        if(card.id==CardId::INVALID)throw std::invalid_argument("Bronze Orb has lost its Stasis card");
        out[8*j]=static_cast<int>(card.id)+1;
        out[8*j+1]=card.upgraded;
        out[8*j+2]=card.costForTurn;
        out[8*j+3]=card.specialData;
        out[8*j+4]=static_cast<int>(card.freeToPlayOnce);
        out[8*j+5]=card.cost;
        out[8*j+6]=static_cast<int>(card.retain);
        out[8*j+7]=card.uniqueId+1;
    }
    return out;
}
PYBIND11_MODULE(_r7_bronze_stasis,m){m.def("read",&capturedCards);}
