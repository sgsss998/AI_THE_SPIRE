#include <stdexcept>
#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_bronze_returned,m){
    m.def("hand",[](const env::Env &env,int steps,int card,int upgrade,int entity){
        if(!env.inBattle || env.done() || env.steps!=steps)throw std::invalid_argument("Different decision");
        int matches=0;
        for(int i=0;i<env.bc.cards.cardsInHand;++i){
            const auto &c=env.bc.cards.hand[i];
            if(int(c.id)+1==card && int(c.upgraded)==upgrade && int(c.uniqueId)+1==entity)++matches;
        }
        return matches==1;
    });
}
