#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
namespace py=pybind11;
// The event assigns its purse before combat. Its potion and cards use two later streams.
PYBIND11_MODULE(_r7_fungi_source,m) {
    m.def("state",[](const env::Env& e) {
        auto& g=e.gc;
        auto words=[](const Random& r){ return py::make_tuple(r.seed0,r.seed1,r.counter); };
        py::dict d;
        d["misc"]=words(g.miscRng);d["card"]=words(g.cardRng);d["potion"]=words(g.potionRng);
        d["rarity"]=g.cardRarityFactor;d["potion_chance"]=g.potionChance;
        return d;
    });
}
