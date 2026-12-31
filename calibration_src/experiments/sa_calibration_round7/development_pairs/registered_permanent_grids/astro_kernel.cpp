#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
using namespace sts::env;

PYBIND11_MODULE(_r7_astro_filtered_pool,m) {
    m.def("relevant",[](const Env& e) {
        return !e.inBattle && !e.done() && e.gc.screenState==ScreenState::CARD_SELECT
            && e.gc.info.selectScreenType==CardSelectScreenType::TRANSFORM_UPGRADE;
    });
    m.def("step",[](Env& e,int action){return e.step(action);});
    m.def("copy",[](Env& dst,const Env& src){dst=src;});
}
