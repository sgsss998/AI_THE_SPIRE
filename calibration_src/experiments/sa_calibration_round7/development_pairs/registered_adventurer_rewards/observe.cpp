#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
namespace py = pybind11;
PYBIND11_MODULE(_r7_dead_adventurer_phase, m) {
    m.def("search", [](const env::Env& e) -> py::object {
        const auto& g=e.gc;
        if(e.inBattle || g.curEvent!=Event::DEAD_ADVENTURER || g.screenState!=ScreenState::EVENT_SCREEN) return py::none();
        return py::make_tuple(g.info.phase,g.info.rewards,static_cast<int>(g.info.encounter));
    });
}
