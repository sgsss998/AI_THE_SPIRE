#include <pybind11/pybind11.h>
#include "env/Env.h"
namespace py=pybind11;
PYBIND11_MODULE(_r7_leader_rng,m){
    m.def("read",[](const sts::env::Env &e){
        if(!e.inBattle)throw std::invalid_argument("Not a live combat");
        py::dict o;
        for(auto z:{std::make_pair("ai",&e.bc.aiRng),std::make_pair("hp",&e.bc.monsterHpRng)}){
            auto r=z.second;o[z.first]=py::make_tuple(r->counter,r->seed0,r->seed1);
        }
        return o;
    });
}
