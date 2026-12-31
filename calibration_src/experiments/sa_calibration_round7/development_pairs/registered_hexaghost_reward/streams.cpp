#include <pybind11/pybind11.h>
#include "env/Env.h"

namespace py = pybind11;
using namespace sts;

static auto words(const Random& r) {
    return py::make_tuple(r.seed0, r.seed1, r.counter);
}

PYBIND11_MODULE(_r7_live_boss_loot_streams, m) {
    m.def("read", [](const env::Env& e, bool in_battle) {
        if (e.inBattle != in_battle)
            throw std::invalid_argument("Wrong side of battle settlement");
        py::dict d;
        d["misc"] = words(in_battle ? e.bc.miscRng : e.gc.miscRng);
        d["potion"] = words(in_battle ? e.bc.potionRng : e.gc.potionRng);
        d["card"] = words(in_battle ? e.bc.cardRng : e.gc.cardRng);
        d["treasure"] = words(e.gc.treasureRng);
        d["rarity"] = e.gc.cardRarityFactor;
        d["potion_chance"] = e.gc.potionChance;
        return d;
    });
}
