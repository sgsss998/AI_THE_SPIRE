#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
PYBIND11_MODULE(_r7_last_doll_chest,m){
    m.def("chest",[](const sts::env::Env &e) {
        return std::make_tuple(int(e.gc.info.chestSize),int(e.gc.info.tier),e.gc.info.haveGold);
    });
}
