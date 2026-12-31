#include <pybind11/pybind11.h>
#include "env/Env.h"

using namespace sts;
using namespace sts::env;

bool matches(Env &env,int action) {
    const auto &game=env.gc;
    if (env.steps!=0 || env.inBattle || env.done() || action!=ACT_CHOOSE+2 ||
        game.cc!=CharacterClass::SILENT || game.ascension!=20 || game.floorNum!=0 ||
        game.curEvent!=Event::NEOW || game.screenState!=ScreenState::EVENT_SCREEN ||
        game.curHp!=59 || game.maxHp!=66 || game.gold!=99 || !env.isValid(action))return false;
    const auto &offer=game.info.neowRewards[2];
    return offer.d==Neow::Drawback::CURSE && offer.r==Neow::Bonus::RANDOM_COLORLESS_2;
}
PYBIND11_MODULE(_neow_curse_card_order,m){
    m.def("matches",&matches);
    m.def("step",[](Env &env,int action){
        if(!matches(env,action))throw std::invalid_argument("Not a current curse-paid A20 rare colorless offer");
        return env.step(action);
    });
}
