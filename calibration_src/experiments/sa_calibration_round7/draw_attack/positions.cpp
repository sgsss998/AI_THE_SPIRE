#include <stdexcept>
#include <vector>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"

PYBIND11_MODULE(_r7_draw_attack_slots, module) {
    module.def("grid", [](const sts::env::Env &env, int steps) {
        if (!env.inBattle || env.done() || env.steps != steps ||
            env.bc.inputState != sts::InputState::CARD_SELECT ||
            env.bc.cardSelectInfo.cardSelectTask != sts::CardSelectTask::SECRET_WEAPON)
            throw std::invalid_argument("Expected the current Secret Weapon grid");
        int positions[sts::CardManager::MAX_GROUP_SIZE];
        int count = env.bc.drawGridOrder(positions);
        return std::vector<int>(positions, positions + count);
    });
}
