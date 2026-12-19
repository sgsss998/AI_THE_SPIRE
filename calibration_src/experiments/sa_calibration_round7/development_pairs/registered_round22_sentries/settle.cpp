#include <array>
#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
namespace py=pybind11;
using env::Env;

struct Turn {
    int steps, round;
    std::array<int,3> hp,maxHp;
    MMID secondPrevious;
    Random afterRoll;
};

static bool trio(const Env& env) {
    if (!env.inBattle || env.bc.monsters.monsterCount!=3) return false;
    for (int i=0;i<3;++i) {
        const auto& m=env.bc.monsters.arr[i];
        if (m.id!=MonsterId::SENTRY || m.idx!=i || m.halfDead || m.isEscapingB || m.escapeNext
                || m.isDeadOrEscaped()!=(i==2)) return false;
    }
    return true;
}

static py::object begin(const Env& e, int steps) {
    const auto& b=e.bc;
    if (e.steps!=steps || !trio(e) || e.done() || b.outcome!=Outcome::UNDECIDED ||
        b.inputState!=InputState::PLAYER_NORMAL || b.actionQueue.size || b.cardQueue.size ||
        b.skipMonsterTurn || b.player.curHp<=0) return py::none();
    const auto& m=b.monsters.arr;
    if (m[0].moveHistory[0]!=MMID::SENTRY_BOLT || m[1].moveHistory[0]!=MMID::SENTRY_BEAM ||
        m[1].moveHistory[1]!=MMID::SENTRY_BOLT || m[0].poison || m[1].poison) return py::none();
    Turn t{steps,b.turn,{}, {},m[1].moveHistory[1],b.aiRng};
    for (int i=0;i<3;++i) {t.hp[i]=m[i].curHp;t.maxHp[i]=m[i].maxHp;}
    t.afterRoll.random(99);
    return py::cast(t);
}

static bool settle(Env& e,const Turn& source) {
    auto& b=e.bc;
    if (!e.done() || !trio(e) || b.outcome!=Outcome::PLAYER_LOSS || e.gc.outcome!=GameOutcome::PLAYER_LOSS ||
        b.player.curHp>0 || e.steps!=source.steps+1 || b.turn!=source.round || b.monsterTurnIdx!=2 ||
        b.actionQueue.size!=1 || b.cardQueue.size ||
        b.aiRng.seed0!=source.afterRoll.seed0 || b.aiRng.seed1!=source.afterRoll.seed1 ||
        b.aiRng.counter!=source.afterRoll.counter) return false;
    auto& m=b.monsters.arr;
    for (int i=0;i<3;++i) if (m[i].curHp!=source.hp[i] || m[i].maxHp!=source.maxHp[i]) return false;
    if (m[0].moveHistory[0]!=MMID::SENTRY_BEAM || m[0].moveHistory[1]!=MMID::SENTRY_BOLT ||
        m[1].moveHistory[0]!=MMID::SENTRY_BOLT || m[1].moveHistory[1]!=MMID::SENTRY_BEAM) return false;
    // The first Sentry finished rolling. The second killed the player before its queued roll.
    m[1].moveHistory[0]=MMID::SENTRY_BEAM;
    m[1].moveHistory[1]=source.secondPrevious;
    return true;
}

PYBIND11_MODULE(_r7_sentry_fatal_second_beam,m) {
    py::class_<Turn>(m,"Turn");
    m.def("begin",&begin);
    m.def("settle",&settle);
}
