#include <pybind11/pybind11.h>
#include <stdexcept>
#include "env/Env.h"
using namespace sts;
static CardInstance dagger(int n) {
    CardInstance card(CardId::RITUAL_DAGGER,false);
    card.specialData=n;
    return card;
}
PYBIND11_MODULE(_r7_instance_extent,m) {
    m.def("fill",[](env::Env& env,int pending){
        if(!env.inBattle || env.gc.floorNum!=50 || env.bc.encounter!=MonsterEncounter::AWAKENED_ONE)
            throw std::invalid_argument("Requires the controlled Act III battle");
        auto &b=env.bc;auto &c=b.cards;
        c.cardsInHand=10;
        for(int i=0;i<10;++i)c.hand[i]=dagger(100+i);
        c.drawPile.clear();c.discardPile.clear();c.exhaustPile.clear();b.nightmares.clear();
        for(int i=0;i<64;++i){
            c.drawPile.push_back(dagger(200+i));c.discardPile.push_back(dagger(300+i));c.exhaustPile.push_back(dagger(400+i));
        }
        for(int i=0;i<pending;++i)b.nightmares.push_back({dagger(500+i),3});
    });
    m.def("draw_order",[](env::Env& env,int mode) {
        if(!env.inBattle || env.gc.floorNum!=50 || env.bc.cards.drawPile.size()!=64)
            throw std::invalid_argument("Expected the controlled pile");
        env.leakControl=mode;
        auto &pile=env.bc.cards.drawPile;pile.clear();pile.push_back(dagger(40));
        CardInstance skill(CardId::GENETIC_ALGORITHM,false);skill.specialData=26;
        pile.push_back(skill);pile.push_back(dagger(400));
    });
}
