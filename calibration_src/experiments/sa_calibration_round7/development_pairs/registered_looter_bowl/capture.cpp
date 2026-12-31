#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
namespace py=pybind11;
PYBIND11_MODULE(_r7_bowl_looter_streams,m){
    m.def("read",[](const env::Env& e){
        const auto& g=e.gc;
        auto words=[](const Random& r){return py::make_tuple(r.seed0,r.seed1,r.counter);};
        py::dict d;d["treasure"]=words(g.treasureRng);d["potion"]=words(g.potionRng);d["card"]=words(g.cardRng);
        d["rarity"]=g.cardRarityFactor;d["potion_chance"]=g.potionChance;
        return d;
    });
}
