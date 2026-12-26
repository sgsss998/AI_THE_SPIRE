#include <pybind11/pybind11.h>
#include "env/Env.h"
namespace py=pybind11;
PYBIND11_MODULE(_r7_shop_prism_slot,m){
    m.def("slots",[](const sts::env::Env& e){
        if(!e.inBattle || e.done())throw std::invalid_argument("Battle required");
        return py::make_tuple(sts::env::OBS_CLASS+2,e.bc.player.orbSlots);
    });
}
