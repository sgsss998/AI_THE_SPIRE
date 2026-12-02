#include <pybind11/pybind11.h>
#include "env/Env.h"

using namespace sts;
using env::Env;

struct Attack {
    int step, turn, maxHp, threshold, hide;
};

static bool solo(const Env& e) {
    return e.inBattle && e.bc.monsters.monsterCount == 1 &&
           e.bc.monsters.arr[0].id == MonsterId::THE_GUARDIAN;
}

static pybind11::object begin(const Env& e, int step) {
    if (!solo(e) || step != e.steps || e.done() || e.bc.player.curHp <= 0 ||
        e.bc.inputState != InputState::PLAYER_NORMAL || e.bc.outcome != Outcome::UNDECIDED)
        return pybind11::none();
    const auto& m = e.bc.monsters.arr[0];
    if (m.isDeadOrEscaped() || m.moveHistory[0] != MMID::THE_GUARDIAN_TWIN_SLAM ||
        m.hasStatus<MS::MODE_SHIFT>() || !m.hasStatus<MS::SHARP_HIDE>())
        return pybind11::none();
    return pybind11::cast(Attack{step, e.bc.turn, m.maxHp, m.miscInfo, m.getStatus<MS::SHARP_HIDE>()});
}

static bool settle(Env& e, const Attack& started) {
    if (!solo(e) || !e.done() || e.steps != started.step + 1 || e.bc.turn != started.turn ||
        e.bc.player.curHp > 0 || e.bc.outcome != Outcome::PLAYER_LOSS ||
        e.gc.outcome != GameOutcome::PLAYER_LOSS || e.bc.monsterTurnIdx != 1)
        return false;
    auto& m = e.bc.monsters.arr[0];
    if (m.isDeadOrEscaped() || m.maxHp != started.maxHp ||
        m.moveHistory[1] != MMID::THE_GUARDIAN_TWIN_SLAM || m.moveHistory[0] != MMID::THE_GUARDIAN_WHIRLWIND ||
        !m.hasStatus<MS::MODE_SHIFT>() || m.hasStatus<MS::SHARP_HIDE>() ||
        m.miscInfo != started.threshold + 10 || m.getStatus<MS::MODE_SHIFT>() != m.miscInfo ||
        e.bc.actionQueue.size < 1)
        return false;
    // Retail queues both power changes behind the two hits. Its next move is already selected.
    m.removeStatus<MS::MODE_SHIFT>();
    m.setHasStatus<MS::SHARP_HIDE>(true);
    m.setStatus<MS::SHARP_HIDE>(started.hide);
    return true;
}

PYBIND11_MODULE(_r7_guardian_lethal_twin_slam, module) {
    pybind11::class_<Attack>(module, "Attack");
    module.def("begin", &begin);
    module.def("settle", &settle);
}
