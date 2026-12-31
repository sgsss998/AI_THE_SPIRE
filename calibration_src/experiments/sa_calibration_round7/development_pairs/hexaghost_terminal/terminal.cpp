#include <array>
#include <stdexcept>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"

using namespace sts;
using sts::env::Env;
using Move = MonsterMoveId;

// The original queues damage, adding Burns, advancing the orb, and rolling the move in that order.
// This binary has already advanced the move and the orb when it queues Sear's damage.
struct BeforeSear {
    std::int64_t step;
    int turn,position,orbs,maxHp,aiCalls;
    Move lastMove;
};

static bool solo(const Env& e) {
    return e.inBattle && e.bc.monsters.monsterCount==1 && e.bc.monsters.arr[0].id==MonsterId::HEXAGHOST;
}
static bool ready(const Env& e) {
    if(!solo(e) || e.done() || e.bc.inputState!=InputState::PLAYER_NORMAL ||
       e.bc.outcome!=Outcome::UNDECIDED || e.bc.player.curHp<=0)return false;
    const auto& m=e.bc.monsters.arr[0];
    return !m.isDeadOrEscaped() && m.idx==0 && m.moveHistory[0]==Move::HEXAGHOST_SEAR;
}
static bool settle(Env& e,const BeforeSear& before) {
    if(!solo(e) || !e.done() || e.steps!=before.step+1 || e.bc.turn!=before.turn ||
       e.bc.outcome!=Outcome::PLAYER_LOSS || e.gc.outcome!=GameOutcome::PLAYER_LOSS || e.bc.player.curHp>0)return false;
    auto& m=e.bc.monsters.arr[0];
    if(m.idx!=before.position || m.maxHp!=before.maxHp || m.isDeadOrEscaped())return false;
    auto next=before.orbs==0?Move::HEXAGHOST_TACKLE:before.orbs==2?Move::HEXAGHOST_INFLAME:Move::HEXAGHOST_INFERNO;
    // A Burn that killed the player before the monster's turn has neither of these two changes.
    if(m.moveHistory[1]!=Move::HEXAGHOST_SEAR || m.moveHistory[0]!=next || m.uniquePower0!=before.orbs+1 ||
       e.bc.monsterTurnIdx!=1 || e.bc.actionQueue.size!=2 || e.bc.aiRng.counter!=before.aiCalls)return false;
    m.moveHistory[0]=Move::HEXAGHOST_SEAR;
    m.moveHistory[1]=before.lastMove;
    m.uniquePower0=before.orbs;
    return true;
}
PYBIND11_MODULE(_r7_hex_sear_terminal,m) {
    pybind11::class_<BeforeSear>(m,"BeforeSear");
    m.def("begin",[](const Env& e,int step)->pybind11::object{
        if(step!=e.steps || !ready(e))return pybind11::none();
        const auto& monster=e.bc.monsters.arr[0];
        return pybind11::cast(BeforeSear{e.steps,e.bc.turn,monster.idx,monster.uniquePower0,monster.maxHp,e.bc.aiRng.counter,monster.moveHistory[1]});
    });
    m.def("settle",&settle);
    m.def("inspect",[](const Env& e){
        if(!solo(e))throw std::invalid_argument("Expected one physical Hexaghost");
        const auto& b=e.bc;const auto& m=b.monsters.arr[0];
        return std::vector<std::int64_t>{e.steps,b.turn,b.player.curHp,b.player.block,int(m.moveHistory[0]),int(m.moveHistory[1]),m.uniquePower0,b.monsterTurnIdx,
                b.aiRng.counter,int(b.outcome),b.actionQueue.size,int(m.curHp),int(m.maxHp),m.strength};
    });
}
