#include <pybind11/pybind11.h>
#include "env/Env.h"
namespace py=pybind11;
PYBIND11_MODULE(_registered_wheel_phase,m) {
    m.def("phase",[](const sts::env::Env &env) {
        const auto &g=env.gc;
        if(env.inBattle || env.done() || g.screenState!=sts::ScreenState::EVENT_SCREEN ||
           g.curEvent!=sts::Event::WHEEL_OF_CHANGE)return py::make_tuple(-1,-1);
        return py::make_tuple(static_cast<int>(g.info.phase),g.info.phase==1?static_cast<int>(g.info.eventData):-1);
    });
}
