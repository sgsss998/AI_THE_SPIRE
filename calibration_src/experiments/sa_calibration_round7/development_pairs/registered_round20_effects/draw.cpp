#include <pybind11/pybind11.h>
#include "env/Env.h"
#include "combat/Actions.h"
using namespace sts;
PYBIND11_MODULE(_r7_single_draw_control,m) {
    m.def("attempt",[](env::Env &e,bool remove) {
        auto &bc=e.bc;
        if(!e.inBattle || e.done() || bc.actionQueue.size || !bc.player.hasStatus<PS::NO_DRAW>() ||
            bc.cards.drawPile.empty() || bc.cards.cardsInHand>=10)return false;
        if(remove)bc.player.removeStatus<PS::NO_DRAW>();
        Actions::DrawCards(1).actFunc(bc);
        return true;
    });
}
