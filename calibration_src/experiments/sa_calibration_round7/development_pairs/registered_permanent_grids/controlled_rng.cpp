#include <pybind11/pybind11.h>
#include "env/Env.h"
PYBIND11_MODULE(_r7_astro_counterfactual,m) {
    m.def("replace_curse_for_fixture",[](sts::env::Env& e,int pos,int expected,int replacement) {
        if(e.inBattle || e.gc.floorNum!=17 || pos<0 || pos>=e.gc.deck.cards.size())return false;
        auto& card=e.gc.deck.cards[pos];
        if(static_cast<int>(card.id)!=expected)throw std::runtime_error("Unexpected original curse at test slot");
        card.id=static_cast<sts::CardId>(replacement);
        int found=0;
        for(auto& row:e.gc.info.toSelectCards)if(row.deckIdx==pos) {
            if(row.card.id!=static_cast<sts::CardId>(expected))throw std::runtime_error("Stale fixture grid");
            row.card=card;
            ++found;
        }
        if(found!=1)throw std::runtime_error("Expected one physical fixture row");
        e.gc.curHp=e.gc.maxHp;
        return true;
    });
    m.def("advance",[](sts::env::Env& e,int count) {
        for(int n=0;n<count;++n)e.gc.miscRng.random(100);
    });
}
