#include <pybind11/pybind11.h>
#include "env/Env.h"
namespace py=pybind11;
PYBIND11_MODULE(_r7_process_observation,m){
    m.def("info",[](const sts::env::Env& e){
        const auto& g=e.gc;
        return py::make_tuple(g.seed,g.mathUtilRng.seed0,g.mathUtilRng.seed1);
    });
    m.def("initial",[](sts::env::Env& e,std::uint64_t a,std::uint64_t b){
        auto& g=e.gc;
        if(e.inBattle||e.done()||g.floorNum!=0||e.steps!=0||(!a&&!b))throw std::invalid_argument("Expected a fresh natural run");
        g.mathUtilRng.seed0=a;g.mathUtilRng.seed1=b;g.mathUtilRng.counter=0;
    });
}
