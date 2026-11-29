// Diagnostic-only matched draw pile. The production release never imports this probe.
#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_split_thorns_fixture,m) {
    m.def("prepare",[](env::Env &e,int thorns){
        auto &bc=e.bc;
        if(!e.inBattle||bc.monsters.monsterCount!=3||
           bc.monsters.arr[0].id!=MonsterId::SPIKE_SLIME_L||
           bc.monsters.arr[2].id!=MonsterId::ACID_SLIME_L||
           !bc.player.hasStatus<PlayerStatus::THORNS>()||
           bc.player.getStatus<PlayerStatus::THORNS>()!=3||
           (thorns!=0&&thorns!=3)||bc.cards.drawPile.size()<12)
            throw std::invalid_argument("Need a live pair, three Thorns, and an adequate draw pile");
        if(!thorns)bc.player.removeStatus<PlayerStatus::THORNS>();
        auto &draw=bc.cards.drawPile;
        for(int j=0;j<5;j++){
            auto &c=draw[draw.size()-1-j];
            if(c.id==CardId::BLOOD_FOR_BLOOD)bc.cards.drawPileBloodCardCount--;
            const int unique=c.uniqueId;
            c=CardInstance(CardId::STRIKE_GREEN,false);
            c.uniqueId=unique;
        }
    });
}
