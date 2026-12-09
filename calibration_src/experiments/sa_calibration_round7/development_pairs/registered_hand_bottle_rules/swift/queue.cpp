#include <array>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
using sts::env::Env;

struct SwiftToyEffect {
    ActionFunction run;
    int code;
    void operator()(BattleContext &b) const {run(b);}
};

static bool allowed(const Env &e,int step,int slot,int wire,int count,int selected,int target,bool spent) {
    const auto &b=e.bc;
    return e.inBattle && !e.done() && e.steps==step && b.outcome==Outcome::UNDECIDED &&
        b.inputState==InputState::CARD_SELECT && b.cardSelectInfo.cardSelectTask==CardSelectTask::DISCARD &&
        b.potionCapacity==2 && slot>=0 && slot<2 && wire==int(Potion::SWIFT_POTION)+1 && target==-1 &&
        b.potions[slot]==(spent?Potion::EMPTY_POTION_SLOT:Potion::SWIFT_POTION) && b.cards.cardsInHand==count &&
        count>=1 && count<=10 && selected>=0 && selected<=count && b.actionQueue.size<=48 &&
        b.player.hasRelic<RelicId::TOY_ORNITHOPTER>() && !b.player.hasRelic<RelicId::SACRED_BARK>() &&
        !b.player.hasRelic<RelicId::MARK_OF_THE_BLOOM>();
}
PYBIND11_MODULE(_r7_swift_toy,M) {
    M.def("allowed",[](const Env &e,int step,int slot,int wire,int count,int selected,int target){
        return allowed(e,step,slot,wire,count,selected,target,false);});
    M.def("settle",[](Env &e,int step,int slot,int wire,int count,int selected,int target){
        if(!allowed(e,step,slot,wire,count,selected,target,true))throw std::invalid_argument("Swift picker or slot changed");
        auto &b=e.bc;auto &q=b.actionQueue;const int size=q.size,pos=q.back;
        b.potions[slot]=Potion::SWIFT_POTION;++b.potionCount;b.drinkPotion(slot);
        if(q.size!=size+2 || b.inputState!=InputState::CARD_SELECT)throw std::runtime_error("Unexpected draw and heal order");
        const int heal=(pos+1)%50;
        q.arr[pos]=SwiftToyEffect{std::move(q.arr[pos]),wire*6};
        q.arr[heal]=SwiftToyEffect{std::move(q.arr[heal]),1024+wire};
    });
    M.def("queue",[](const Env &e){
        std::array<int,50> values{};
        if(e.inBattle && !e.done()){
            const auto &q=e.bc.actionQueue;
            for(int i=0;i<q.size;i++){const auto *p=q.arr[(q.front+i)%50].target<SwiftToyEffect>();if(p)values[i]=p->code;}
        }
        return values;
    });
}
