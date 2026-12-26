#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
PYBIND11_MODULE(_r7_louse_control, m) {
    m.def("raise_control_hp", [](const env::Env &original, env::Env &copy) {
        if (&original == &copy || !original.inBattle || !copy.inBattle || copy.bc.monsters.monsterCount != 2)
            throw std::invalid_argument("Two independent louse battles required");
        auto &target=copy.bc.monsters.arr[1];
        if (target.id!=MonsterId::RED_LOUSE || target.curHp!=12 || target.maxHp!=12 || target.block ||
            !target.hasStatus<MonsterStatus::CURL_UP>() || target.getStatus<MonsterStatus::CURL_UP>()!=11)
            throw std::invalid_argument("Control starts with the recorded undamaged louse");
        target.curHp=target.maxHp=24;
    });
}
