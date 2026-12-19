#include <pybind11/pybind11.h>
#include "env/Env.h"

using namespace sts;
using namespace sts::env;

bool eligible(const Env &env,int drawback) {
    const auto &g=env.gc;
    if (env.inBattle || env.done() || env.steps!=0 || g.cc!=CharacterClass::SILENT ||
        g.ascension!=20 || g.floorNum!=0 || g.curEvent!=Event::NEOW || g.screenState!=ScreenState::EVENT_SCREEN ||
        g.curHp!=59 || g.maxHp!=66 || g.gold!=99 || g.deck.size()!=13) return false;
    const auto &option=g.info.neowRewards[2];
    return option.r==Neow::Bonus::TRANSFORM_TWO_CARDS && static_cast<int>(option.d)+1==drawback && env.isValid(ACT_CHOOSE+2);
}

PYBIND11_MODULE(_neow_transform_two,m) {
    m.def("eligible",&eligible);
    m.def("open",[](Env &env,int drawback) {
        if (!eligible(env,drawback)) throw std::invalid_argument("Changed Neow transform offer");
        return env.step(ACT_CHOOSE+2);
    });
    m.def("pick",[](Env &env,int slot,int deckPosition,int already) {
        const auto &g=env.gc;
        if (g.curEvent!=Event::NEOW || g.screenState!=ScreenState::CARD_SELECT || g.floorNum!=0 ||
            g.info.selectScreenType!=CardSelectScreenType::TRANSFORM || g.info.toSelectCount!=2 ||
            g.info.haveSelectedCards.size()!=already || env.steps!=1+already || slot<0 ||
            slot>=g.info.toSelectCards.size() || g.info.toSelectCards[slot].deckIdx!=deckPosition ||
            !env.isValid(ACT_CHOOSE+slot)) throw std::invalid_argument("Unbound transformation target");
        return env.step(ACT_CHOOSE+slot);
    });
}
