#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
using namespace sts::env;
static bool ordinary(const Env &e) {
    return !e.done() && e.inBattle && e.bc.outcome==Outcome::UNDECIDED &&
           (e.gc.curRoom==Room::MONSTER || e.gc.curRoom==Room::ELITE) &&
           !(e.bc.player.hasRelic<RelicId::TOY_ORNITHOPTER>());
}
PYBIND11_MODULE(_r7_hand_escape_clock,m) {
    m.def("allowed",[](const Env &e,int step,int slot){
        if(!ordinary(e) || e.steps!=step || e.bc.smoked || e.bc.inputState!=InputState::CARD_SELECT ||
           slot<0 || slot>=e.bc.potionCapacity || e.bc.potions[slot]!=Potion::SMOKE_BOMB) return false;
        if(isBossEncounter(e.bc.encounter) || e.bc.encounter==MonsterEncounter::SHIELD_AND_SPEAR) return false;
        return true;
    });
    m.def("mark",[](Env &e,int step,int slot){
        if(!ordinary(e) || e.steps!=step || e.bc.smoked || e.bc.inputState!=InputState::CARD_SELECT ||
           slot<0 || slot>=e.bc.potionCapacity || e.bc.potions[slot]!=Potion::EMPTY_POTION_SLOT)
            throw std::invalid_argument("Smoke use did not consume its original slot");
        e.bc.smoked=true;
    });
    m.def("elapsed",[](Env &e,int step){
        if(!ordinary(e) || !e.bc.smoked || e.steps!=step)throw std::invalid_argument("No pending original escape");
        auto &b=e.bc;
        if(e.record && !e.episode.floors.empty()){
            auto &f=e.episode.floors.back();f.hpAfter=b.player.curHp;f.turns=b.turn;
        }
        b.outcome=Outcome::PLAYER_VICTORY;b.exitBattle(e.gc);e.inBattle=false;e.multiSel.clear();
        e.matchFirst=-1;e.matchSeen.fill(CardId::INVALID);++e.steps;
        if(e.gc.screenState!=ScreenState::REWARDS)throw std::runtime_error("Original empty reward screen expected");
    });
    m.def("pending",[](const Env &e){return e.inBattle && e.bc.smoked;});
}
