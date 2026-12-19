#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
using namespace sts::env;
struct DeferredTargetPotion {
    ActionFunction original;
    int code;
    void operator()(BattleContext &c) const {original(c);}
};
PYBIND11_MODULE(_r7_hand_targeted,m) {
    m.def("queue",[](const Env &e){
        std::array<int,50> out{};
        if (!e.inBattle || e.done()) return out;
        const auto &q=e.bc.actionQueue;
        for(int i=0;i<q.size;++i) {
            auto a=q.arr[(q.front+i)%50].target<DeferredTargetPotion>();
            if(a) out[i]=a->code;
        }
        return out;
    });
    m.def("drink",[](Env &e,int step,int task,int slot,int wire,int target){
        auto &b=e.bc;
        if(e.done() || !e.inBattle || e.steps!=step || b.inputState!=InputState::CARD_SELECT ||
           int(b.cardSelectInfo.cardSelectTask)!=task || slot<0 || slot>=b.potionCapacity || int(b.potions[slot])+1!=wire ||
           target<0 || target>=b.monsters.monsterCount || !b.monsters.arr[target].isTargetable() || b.potionCount<1 || b.player.hasRelic<RelicId::TOY_ORNITHOPTER>())
            throw std::invalid_argument("Card potion or hand window changed");
        if(b.potions[slot]!=Potion::WEAK_POTION && b.potions[slot]!=Potion::FEAR_POTION)
            throw std::invalid_argument("Different targeted potion expected");
        auto &q=b.actionQueue;int start=q.back,prior=q.size;
        if(prior>=49)throw std::invalid_argument("No room for deferred card effect");
        b.drinkPotion(slot,target);
        if(q.size!=prior+1 || b.inputState!=InputState::CARD_SELECT) throw std::runtime_error("Card effect unexpectedly resolved immediately");
        q.arr[start]=DeferredTargetPotion{std::move(q.arr[start]),wire*6+1+target};++e.steps;
    });
}
