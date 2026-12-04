#include <pybind11/pybind11.h>
#include "env/Env.h"

using namespace sts;
using namespace sts::env;

bool opening(const Env& env) {
    const auto& g = env.gc;
    return !env.inBattle && !env.done() && env.steps == 0 && g.cc == CharacterClass::SILENT
        && g.ascension == 20 && g.floorNum == 0 && g.curEvent == Event::NEOW
        && g.screenState == ScreenState::EVENT_SCREEN && g.curHp > 0 && g.curHp <= g.maxHp;
}

PYBIND11_MODULE(_neow_rules_step,m) {
    m.def("opening",&opening);
    m.def("step",[](Env& env, int action){
        if (!opening(env) || action < ACT_CHOOSE || action >= ACT_CHOOSE+4 || !env.isValid(action))
            throw std::invalid_argument("Expected a legal Silent A20 Neow opening option");
        return env.step(action);
    });
    // A separate, new Env for numerical boundary regression only.
    m.def("make_case",[](int hp,int maxHp,int bonus,int drawback){
        if (hp<=0 || maxHp<hp || maxHp>999 || bonus<1 || bonus>19 || drawback<2 || drawback>7)
            throw std::invalid_argument("Invalid audit inputs");
        auto env=std::make_unique<Env>();
        env->reset(1,20,true,CharacterClass::SILENT);
        env->gc.curHp=hp;
        env->gc.maxHp=maxHp;
        env->gc.info.neowRewards[2] = {static_cast<Neow::Bonus>(bonus-1),
                                       static_cast<Neow::Drawback>(drawback-1)};
        return env;
    });
}
