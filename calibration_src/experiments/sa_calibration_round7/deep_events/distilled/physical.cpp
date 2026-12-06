#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
namespace py=pybind11;
using namespace sts;
PYBIND11_MODULE(_r7_discovery_evidence,m) {
    m.def("read",[](const env::Env &e){
        if(!e.inBattle||e.done())throw std::invalid_argument("Active combat required");
        const auto &bc=e.bc;
        std::vector<std::array<int,3>> exhausted;
        for(const auto &c:bc.cards.exhaustPile)exhausted.push_back({int(c.id)+1,c.uniqueId,c.costForTurn});
        const auto &r=bc.shuffleRng;
        return py::make_tuple(exhausted,py::make_tuple(r.seed0,r.seed1,r.counter),bc.player.block);
    });
}
