#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"

using namespace sts;
using namespace sts::env;

bool is_box(Env& env, int expected_step) {
    auto &gc=env.gc;
    return env.steps==expected_step && !env.done() && !env.inBattle &&
        gc.cc==CharacterClass::SILENT && gc.ascension==20 && gc.act==1 &&
        gc.curHp>0 && gc.floorNum>0 && gc.curEvent==Event::BIG_FISH &&
        gc.screenState==ScreenState::EVENT_SCREEN && env.isValid(ACT_CHOOSE+2);
}

PYBIND11_MODULE(_ordered_fish_box, module) {
    module.def("choose_box", [](Env &env, int expected_step){
        if (!is_box(env, expected_step))
            throw std::invalid_argument("Expected the current Big Fish box option");
        return env.step(ACT_CHOOSE+2);
    });
    // Test-only copy; no caller can add relics to a live policy session through this function.
    module.def("existing_charm_control", [](const Env &original, int step, int charge){
        Env fixture=original;
        if (!is_box(fixture,step) || charge<0 || charge>2 || fixture.gc.hasRelic(RelicId::OMAMORI))
            throw std::invalid_argument("Expected a fresh Big Fish control and 0-2 charges");
        auto &gc=fixture.gc;
        gc.obtainRelic(RelicId::OMAMORI);
        gc.relics.getRelicValueRef(RelicId::OMAMORI)=charge;
        int old=gc.deck.size();
        if (!fixture.step(ACT_CHOOSE+2))throw std::runtime_error("Box rejected");
        return std::make_pair(gc.deck.size()-old,gc.relics.getRelicValueRef(RelicId::OMAMORI));
    });
}
