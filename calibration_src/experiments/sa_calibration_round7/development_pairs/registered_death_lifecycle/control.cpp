#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_death_causal_control,m) {
    m.def("turn_off_horn",[](env::Env &copy, int revision) {
        if (!copy.inBattle || copy.done() || copy.steps!=revision || !copy.bc.player.hasRelic<RelicId::GREMLIN_HORN>()) return false;
        copy.bc.player.setHasRelic<RelicId::GREMLIN_HORN>(false);
        return true;
    });
}
