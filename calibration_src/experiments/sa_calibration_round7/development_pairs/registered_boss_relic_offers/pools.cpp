#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
namespace py=pybind11;
PYBIND11_MODULE(_r7_bell_shelves,m) {
    m.def("read",[](const sts::env::Env &e) {
        auto ids=[](const std::vector<sts::RelicId> &v){
            std::vector<int> out;for(auto r:v)out.push_back(static_cast<int>(r)+1);return out;
        };
        const auto &g=e.gc;py::dict d;
        d["boss"]=ids(g.bossRelicPool);d["common"]=ids(g.commonRelicPool);
        d["uncommon"]=ids(g.uncommonRelicPool);d["rare"]=ids(g.rareRelicPool);
        d["relic_rng"]=py::make_tuple(g.relicRng.seed0,g.relicRng.seed1,g.relicRng.counter);
        return d;
    });
}
