#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
using namespace sts::env;
PYBIND11_MODULE(_r7_permanent_event_transform,m) {
    m.def("select",[](Env& e,int action){
        if (e.inBattle || e.done() || e.gc.screenState!=ScreenState::CARD_SELECT ||
            e.gc.info.selectScreenType!=CardSelectScreenType::TRANSFORM ||
            !(e.gc.curEvent==Event::AUGMENTER || e.gc.curEvent==Event::TRANSMORGRIFIER) ||
            e.gc.info.transformRng!=MISC_RNG || action<81 || action>=81+e.gc.info.toSelectCards.size())return false;
        return e.step(action);
    });
}
