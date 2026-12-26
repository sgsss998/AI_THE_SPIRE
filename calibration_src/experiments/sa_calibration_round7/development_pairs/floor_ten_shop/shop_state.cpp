#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
namespace py=pybind11;
PYBIND11_MODULE(_r7_first_shard_shop,m) {
    m.def("snapshot",[](const env::Env& env){
        const auto& g=env.gc;
        auto rng=[](const Random& r){return py::make_tuple(r.seed0,r.seed1,r.counter);};
        auto pool=[](const std::vector<RelicId>& v){std::vector<int> ids;for(auto r:v)ids.push_back(int(r)+1);return ids;};
        py::dict d;d["card"]=rng(g.cardRng);d["merchant"]=rng(g.merchantRng);d["potion"]=rng(g.potionRng);
        d["relic"]=rng(g.relicRng);d["bias"]=g.cardRarityFactor;d["purges"]=g.shopRemoveCount;
        d["bank"]=g.hasRelic(RelicId::MAW_BANK) ? g.relics.getRelicValue(RelicId::MAW_BANK) : -1;
        d["common"]=pool(g.commonRelicPool);d["uncommon"]=pool(g.uncommonRelicPool);d["rare"]=pool(g.rareRelicPool);
        d["shop"]=pool(g.shopRelicPool);return d;
    });
}
