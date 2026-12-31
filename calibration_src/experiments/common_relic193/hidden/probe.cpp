// Test-only intervention between Env.reset and its first external observation.
#include <algorithm>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
using namespace sts::env;
namespace py=pybind11;
namespace {
std::vector<int> ids(const std::vector<RelicId>& pool) {
    std::vector<int> result;
    for (auto id:pool) result.push_back(static_cast<int>(id)+1);
    return result;
}
py::dict audit(const Env& env) {
    const auto& g=env.gc;
    py::list rng;
    for (auto r:{&g.aiRng,&g.cardRandomRng,&g.cardRng,&g.eventRng,&g.mathUtilRng,&g.merchantRng,&g.miscRng,
                 &g.monsterHpRng,&g.monsterRng,&g.neowRng,&g.potionRng,&g.relicRng,&g.shuffleRng,&g.treasureRng})
        rng.append(py::make_tuple(r->counter,r->seed0,r->seed1));
    py::dict d;
    d["seed"]=g.seed; d["steps"]=env.steps; d["floor"]=g.floorNum; d["all_rng"]=rng;
    d["common"]=ids(g.commonRelicPool); d["uncommon"]=ids(g.uncommonRelicPool);
    d["rare"]=ids(g.rareRelicPool); d["shop"]=ids(g.shopRelicPool); d["boss"]=ids(g.bossRelicPool);
    return d;
}
}
PYBIND11_MODULE(_hidden_neow_common_test,m) {
    m.def("audit", &audit);
    m.def("swap_head", [](Env& env,int expected_head,int new_head) {
        auto& p=env.gc.commonRelicPool;
        if (env.gc.floorNum!=0 || env.steps!=0 || env.inBattle || p.size()!=33 || expected_head==new_head
            || int(p.front())+1!=expected_head)
            throw std::invalid_argument("Expected an unopened, signed head on A20 reset");
        auto next=std::find(p.begin()+1,p.end(),static_cast<RelicId>(new_head-1));
        if(next==p.end()) throw std::invalid_argument("Requested relic must already exist in the common pool");
        const int pos=static_cast<int>(next-p.begin());
        std::iter_swap(p.begin(),next);
        return pos;
    });
}
