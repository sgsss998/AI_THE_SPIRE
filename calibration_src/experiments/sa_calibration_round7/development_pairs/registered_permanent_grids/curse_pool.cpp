#include <array>
#include <cstdint>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "game/Game.h"

PYBIND11_MODULE(_r7_astrolabe_curse_pool,m) {
    m.def("transform",[](int excluded,std::uint64_t first,std::uint64_t second,int counter) {
        sts::Random rng;
        rng.seed0=first;
        rng.seed1=second;
        rng.counter=counter;
        const auto card=sts::getRandomCurse(rng,static_cast<sts::CardId>(excluded));
        return pybind11::make_tuple(static_cast<int>(card),rng.seed0,rng.seed1,rng.counter);
    });
}
