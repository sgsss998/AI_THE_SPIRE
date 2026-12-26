#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
namespace py=pybind11;

static py::list branch(const env::Env &start) {
    const auto &before=start.gc;
    if(start.inBattle || before.screenState!=ScreenState::CARD_SELECT || before.info.selectScreenType!=CardSelectScreenType::BONFIRE_SPIRITS)
        throw std::invalid_argument("Expected open original sacrifice list");
    py::list result;
    for(int i=0;i<before.info.toSelectCards.size();i++){
        auto test=start;
        const int pos=before.info.toSelectCards[i].deckIdx;
        if(!test.isValid(81+i)||!test.step(81+i))throw std::logic_error("Could not settle original grid choice");
        const auto &after=test.gc;
        if(after.screenState!=ScreenState::MAP_SCREEN || after.deck.cards.size()+1!=before.deck.cards.size())
            throw std::logic_error("Did not leave the shrine with one card removed");
        for(int j=0;j<after.deck.cards.size();j++){
            const auto &wanted=before.deck.cards[j+(j>=pos)], &actual=after.deck.cards[j];
            if(wanted.id!=actual.id || wanted.upgraded!=actual.upgraded || wanted.misc!=actual.misc)
                throw std::logic_error("Wrong surviving deck");
        }
        py::dict r;
        r["position"]=pos;r["card_id"]=int(before.deck.cards[pos].id)+1;
        r["hp"]=after.curHp;r["maximum"]=after.maxHp;r["gold"]=after.gold;
        r["spirit_poop"]=after.hasRelic(RelicId::SPIRIT_POOP);
        r["same_potions"]=(before.potions==after.potions);
        result.append(r);
    }
    return result;
}
PYBIND11_MODULE(_r7_third_act_bonfire_payments,m){m.def("branch",&branch);}
