#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
namespace py=pybind11;
PYBIND11_MODULE(_r7_mass_implant,m){
    m.def("read",[](const env::Env&e,int step,int floor){
        if(e.steps!=step||e.gc.floorNum!=floor||e.bc.floorNum!=floor||e.bc.monsters.monsterCount!=1)return false;
        const auto& actor=e.bc.monsters.arr[0];
        return actor.id==MonsterId::WRITHING_MASS&&actor.miscInfo==1;
    });
}
