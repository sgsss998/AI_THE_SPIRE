#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
namespace py=pybind11;
PYBIND11_MODULE(_r7_city_chest_rng,m) {
    m.def("snapshot",[](const env::Env&e){
        const auto &g=e.gc;py::dict result;
        auto add=[&](const char *name,const Random&r){result[name]=py::make_tuple(r.counter,r.seed0,r.seed1);};
        add("ai",g.aiRng);add("cardRandom",g.cardRandomRng);add("card",g.cardRng);add("event",g.eventRng);
        add("math",g.mathUtilRng);add("merchant",g.merchantRng);add("misc",g.miscRng);add("monsterHp",g.monsterHpRng);
        add("monster",g.monsterRng);add("neow",g.neowRng);add("potion",g.potionRng);add("relic",g.relicRng);
        add("shuffle",g.shuffleRng);add("treasure",g.treasureRng);return result;
    });
}
