#include <array>
#include <stdexcept>
#include <vector>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"

// The observer is installed only on a disposable copy. It executes the same queued
// callbacks, stopping when the named live monster first reaches zero. The ordinary
// engine completes the rest, and callers compare the complete result to the real step.
using namespace sts;
using sts::env::Env;
using MS=MonsterStatus;
using Point=std::array<int,7>;

static Point snapshot(const Monster& m){
    return {m.curHp,m.block,m.getStatus<MS::STRENGTH>(),m.getStatus<MS::ANGRY>(),
            m.getStatus<MS::POISON>(),m.getStatus<MS::CHOKED>(),int(m.isTargetable())};
}
static std::vector<std::pair<int,Point>> trace(Env& copy,int physical,int slot){
    if(!copy.inBattle||!copy.isValid(physical)||slot<0||slot>=copy.bc.monsters.monsterCount||
       copy.bc.monsters.arr[slot].id!=MonsterId::MAD_GREMLIN||!copy.bc.monsters.arr[slot].isAlive()||
       !copy.bc.actionQueue.isEmpty()||!copy.bc.cardQueue.isEmpty()||copy.bc.inputState!=InputState::PLAYER_NORMAL)
        return {};
    std::vector<std::pair<int,Point>> history{{0,snapshot(copy.bc.monsters.arr[slot])}};
    copy.bc.addToTop(Action{[slot,&history](BattleContext& b){
        for(int count=0;count<256 && b.inputState==InputState::EXECUTING_ACTIONS &&
                b.outcome==Outcome::UNDECIDED && b.monsters.arr[slot].curHp>0;count++){
            int kind=0;
            if (!b.actionQueue.isEmpty()){
                auto act=std::move(b.actionQueue.popFront());act(b);kind=1;
            } else if (!b.cardQueue.isEmpty()){
                const auto item=b.cardQueue.popFront();b.playCardQueueItem(item);kind=2;
            } else {
                if(b.cards.cardsInHand+b.cards.discardPile.size()+b.cards.drawPile.size()==0)return;
                if(b.monsterTurnIdx<b.monsters.monsterCount){b.monsters.doMonsterTurn(b);kind=3;}
                else{
                    b.monsters.skipTurn.reset();
                    if(b.turnHasEnded){b.afterMonsterTurns();kind=4;}
                    else if(b.endTurnQueued){b.endTurnQueued=false;b.onTurnEnding();kind=5;}
                    else return;
                }
            }
            auto next=snapshot(b.monsters.arr[slot]);
            if(next!=history.back().second)history.emplace_back(kind,next);
        }
    }});
    if(!copy.step(physical))return {};
    return history;
}
PYBIND11_MODULE(_r7_anger_actions,m){m.def("trace",&trace);}
