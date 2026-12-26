#include <pybind11/pybind11.h>
#include "env/Env.h"
#include "combat/Actions.h"
#include <cstring>
using namespace sts;
using namespace sts::env;

// Identify the actual pending function. Check its captured magnitude on an independent copy
// with sufficient missing HP, including runs whose real current HP is already near maximum.
static bool pendingFive(const Env &env) {
    if (!env.inBattle || env.done()) return false;
    const auto &source=env.bc;
    if(source.actionQueue.size!=1 || source.cardQueue.size!=0 || source.player.maxHp<=10) return false;
    const auto &queue=source.actionQueue;
    const auto &callback=queue.arr[queue.front];
    auto expected=Actions::HealPlayer(5);
    if (queue.bits[queue.front]!=expected.clearOnCombatVictory ||
        std::strcmp(callback.target_type().name(), expected.actFunc.target_type().name())!=0) return false;
    auto trial=source;
    trial.player.curHp=trial.player.maxHp-10;
    int previous=trial.player.curHp;
    callback(trial);
    return trial.player.curHp==previous+5;
}
PYBIND11_MODULE(_r7_discovery_heal_five, module) {
    module.def("pending", &pendingFive);
}
