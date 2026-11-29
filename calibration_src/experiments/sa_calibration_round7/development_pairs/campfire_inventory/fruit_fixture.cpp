#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_campfire_fruit_fixture,m) {
    m.def("replace_first_fire",[](env::Env &engine) {
        auto &g=engine.gc;
        if(engine.inBattle || g.floorNum!=14 || !g.hasRelic(RelicId::COFFEE_DRIPPER)
                || g.potionCount!=2 || g.potions[0]!=Potion::FIRE_POTION || g.potions[1]!=Potion::FIRE_POTION)
            throw std::invalid_argument("Expected two Fire Potions immediately before the floor 15 campfire");
        g.potions[0]=Potion::FRUIT_JUICE;
    });
}
