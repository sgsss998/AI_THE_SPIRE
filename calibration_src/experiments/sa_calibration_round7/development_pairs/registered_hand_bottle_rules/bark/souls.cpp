#include <algorithm>
#include <array>
#include <vector>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
using sts::env::Env;

using Row = std::array<int,7>;
static Row row(const CardInstance& c){
    return {static_cast<int>(c.id)+1,c.uniqueId,c.upgraded,c.cost,c.costForTurn,c.freeToPlayOnce,c.specialData};
}
PYBIND11_MODULE(_r7_live_discard_souls,m){
    m.def("restore",[](Env& e,int step,const std::vector<Row>& requested){
        if(!e.inBattle || e.done() || e.steps!=step || e.bc.outcome!=Outcome::UNDECIDED)
            throw std::invalid_argument("Stale original Soul cost reset");
        auto& cards=e.bc.cards;std::vector<CardInstance*> found;
        for(const auto& expected:requested){
            CardInstance* chosen=nullptr;
            for(int j=0;j<cards.cardsInHand;j++){
                auto& c=cards.hand[j];
                if(c.uniqueId==expected[1]){
                    if(chosen || row(c)!=expected || c.costForTurn>0)
                        throw std::invalid_argument("Expected the exact hand occurrence immediately after Liquid Memories");
                    chosen=&c;
                }
            }
            if(!chosen || std::find(found.begin(),found.end(),chosen)!=found.end())
                throw std::invalid_argument("A returned card is missing or duplicated");
            found.push_back(chosen);
        }
        // AbstractCard.clearPowers calls resetAttributes, which copies cost to costForTurn.
        // Base damage/block/magic and their displayed modifiers are derived in the compact engine.
        for(auto* c:found)c->costForTurn=c->cost;
    });
}
