#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
namespace py = pybind11;
PYBIND11_MODULE(_r7_closed_cursed_chest, module) {
    module.def("read", [](const env::Env &env) {
        const auto &g = env.gc;
        if (env.inBattle || g.screenState != ScreenState::TREASURE_ROOM)
            throw std::invalid_argument("Expected an unopened treasure room");
        return py::make_tuple(static_cast<int>(g.info.chestSize), static_cast<int>(g.info.tier), g.info.haveGold);
    });
}
