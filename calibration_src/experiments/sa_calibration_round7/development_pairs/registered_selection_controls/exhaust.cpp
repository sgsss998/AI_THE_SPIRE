#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_exhaust_card_animation,m){
    m.def("change",[](env::Env &e,int step,int id,int from,int to){
        if(!e.inBattle || e.done() || e.steps!=step || e.bc.outcome!=Outcome::UNDECIDED ||
            !((from==0 && to==3) || (from==3 && to==0)))throw std::invalid_argument("Outside original exhaustion animation");
        CardInstance *found=nullptr;
        for(auto &card:e.bc.cards.exhaustPile)if(card.uniqueId==id){
            if(found || card.id!=CardId::NIGHTMARE || card.upgraded || card.cost!=3 || card.costForTurn!=from || card.freeToPlayOnce)
                throw std::invalid_argument("Original exhausted Nightmare no longer matches");
            found=&card;
        }
        if(!found)throw std::invalid_argument("Exhausted Nightmare occurrence missing");
        found->costForTurn=to;
    });
}
