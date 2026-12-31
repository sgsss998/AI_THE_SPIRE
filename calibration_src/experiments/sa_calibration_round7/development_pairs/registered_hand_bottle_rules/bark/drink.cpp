#include <array>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
using sts::env::Env;
struct BarkMemory {
    ActionFunction run;
    void operator()(BattleContext& battle) const {run(battle);}
};

static bool eligible(const Env& e,int step,int slot,int count,bool spent){
    const auto& b=e.bc;
    return e.inBattle && !e.done() && e.steps==step && b.outcome==Outcome::UNDECIDED &&
        b.inputState==InputState::CARD_SELECT && b.cardSelectInfo.cardSelectTask==CardSelectTask::DISCARD &&
        b.cardSelectInfo.pickCount==1 && b.player.cardsPlayedThisTurn==1 && b.player.cardsDiscardedThisTurn==0 &&
        b.cards.discardPile.size()>=1 && b.cards.discardPile.size()<=58 && b.actionQueue.size==1 && b.cards.cardsInHand==count && count>=2 && count<=9 &&
        b.potionCapacity==2 && slot>=0 && slot<2 &&
        b.potions[slot]==(spent?Potion::EMPTY_POTION_SLOT:Potion::LIQUID_MEMORIES) && b.potions[1-slot]==Potion::EMPTY_POTION_SLOT &&
        b.player.hasRelic<RelicId::SACRED_BARK>() && !b.player.hasRelic<RelicId::TOY_ORNITHOPTER>() && b.actionQueue.size<48;
}
PYBIND11_MODULE(_r7_bark_hand_memories,m){
    m.def("available",[](const Env& e,int step,int slot,int count){return eligible(e,step,slot,count,false);});
    m.def("enqueue",[](Env& e,int step,int slot,int count){
        if(!eligible(e,step,slot,count,true))throw std::invalid_argument("Expected the consumed hand potion");
        auto& b=e.bc;auto& q=b.actionQueue;int size=q.size,pos=q.back;
        b.potions[slot]=Potion::LIQUID_MEMORIES;++b.potionCount;b.drinkPotion(slot);
        if(q.size!=size+1 || b.inputState!=InputState::CARD_SELECT)throw std::runtime_error("Double Liquid changed the original picker");
        q.arr[pos]=BarkMemory{std::move(q.arr[pos])};
    });
    m.def("commit",[](Env& e,int step,int first,int second,int firstId,int secondId){
        if(!e.inBattle || e.done() || e.steps!=step || e.bc.inputState!=InputState::CARD_SELECT ||
           e.bc.cardSelectInfo.cardSelectTask!=CardSelectTask::LIQUID_MEMORIES_POTION || e.bc.cardSelectInfo.pickCount!=2 ||
           first==second || !e.isValid(81+first) || !e.isValid(81+second) || e.bc.cards.cardsInHand>8 ||
           e.bc.cards.discardPile.at(first).uniqueId!=firstId || e.bc.cards.discardPile.at(second).uniqueId!=secondId)
            throw std::invalid_argument("Expected the same two distinct discard occurrences");
        // Stage both decisions on a copy. The true grid publishes no intermediate card movement.
        Env next=e;
        next.bc.chooseDiscardToHandCard(first,true);
        next.bc.cardSelectInfo.pickCount=1;
        const int shifted=second-(second>first);
        if(!next.isValid(81+shifted) || !next.step(81+shifted) || next.steps!=step+1)
            throw std::runtime_error("Cannot atomically commit the second discard");
        e=std::move(next);
    });
    m.def("queue",[](const Env& e){
        std::array<int,50> result{};
        if(!e.inBattle || e.done())return result;
        const auto& q=e.bc.actionQueue;
        for(int i=0;i<q.size;i++)
            if(q.arr[(q.front+i)%50].target<BarkMemory>())result[i]=(int(Potion::LIQUID_MEMORIES)+1)*6;
        return result;
    });
}
