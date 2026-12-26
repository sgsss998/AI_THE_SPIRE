#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "combat/MonsterGroup.h"
#include "game/Random.h"
#include "env/Env.h"

namespace py=pybind11;
using namespace sts;
PYBIND11_MODULE(_r7_live_gremlin_random,m) {
    m.def("draw",[](const sts::env::Env &e, const std::vector<bool> &alive, int n,
                    std::uint64_t seed, const std::vector<std::uint64_t> &words) {
        if(!e.inBattle || e.bc.encounter!=MonsterEncounter::GREMLIN_LEADER || alive.size()!=4 || n<1 || n>100)
            throw std::invalid_argument("Expected live Gremlin Leader and four occupied storages");
        auto original=e.bc.monsters;original.monstersAlive=0;
        for(int i=0;i<4;++i) {
            original.arr[i].curHp=alive[i]?1:0;original.arr[i].halfDead=false;
            original.monstersAlive+=alive[i];
        }
        if(original.monstersAlive==0)throw std::invalid_argument("No targets");
        Random rng(seed);
        if(!words.empty()) {
            if(words.size()!=3)throw std::invalid_argument("Invalid RNG state");
            rng.counter=words[0];rng.seed0=words[1];rng.seed1=words[2];
        }
        std::vector<int> targets;
        for(int i=0;i<n;++i)targets.push_back(original.getRandomMonsterIdx(rng,true));
        return py::make_tuple(targets,rng.counter,rng.seed0,rng.seed1);
    });
}
