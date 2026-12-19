#include <pybind11/pybind11.h>
#include "env/Env.h"
#include "game/Map.h"
using namespace sts;
namespace py = pybind11;
PYBIND11_MODULE(_r7_elite_reward_map, m) {
    m.def("position", [](const env::Env& e) {
        const auto& g = e.gc;
        if (!g.map || !e.inBattle) throw std::invalid_argument("Missing elite combat map");
        return py::make_tuple(g.curMapNodeX,g.curMapNodeY,g.map->burningEliteX,g.map->burningEliteY);
    });
}
