#include <stdexcept>
#include <pybind11/pybind11.h>
#include "env/Env.h"

using namespace sts;

PYBIND11_MODULE(_r7_tail_test_pair, module) {
    module.def("set_charge", [](env::Env &env, bool ready) {
        if (env.inBattle || env.done() || env.gc.ascension != 20 ||
            !env.gc.hasRelic(RelicId::LIZARD_TAIL) || env.gc.curHp != 4)
            throw std::invalid_argument("Expected a living four-HP Silent with Lizard Tail outside combat");
        auto &charge = env.gc.relics.getRelicValueRef(RelicId::LIZARD_TAIL);
        if (charge != 1) throw std::invalid_argument("Test requires the naturally unspent tail");
        charge = ready ? 1 : 0;
    });
}
