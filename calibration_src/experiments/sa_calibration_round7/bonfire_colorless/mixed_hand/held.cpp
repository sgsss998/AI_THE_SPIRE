#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
using namespace sts::env;
struct HeldDuringDiscard {
    ActionFunction original;
    int code;
    void operator()(BattleContext& game)const {original(game);}
};
PYBIND11_MODULE(_r7_discard_held,m){
    m.def("queue",[](const Env& env){
        std::array<int,50> codes{};
        if(env.inBattle && !env.done()){
            const auto& q=env.bc.actionQueue;
            for(int i=0;i<q.size;i++){
                auto tag=q.arr[(q.front+i)%50].target<HeldDuringDiscard>();
                if(tag)codes[i]=tag->code;
            }
        }
        return codes;
    });
    m.def("drink",[](Env& env,int step,int slot,int wire){
        auto& b=env.bc;
        if(!env.inBattle || env.done() || env.steps!=step || b.inputState!=InputState::CARD_SELECT ||
           b.cardSelectInfo.cardSelectTask!=CardSelectTask::DISCARD || slot<0 || slot>=b.potionCapacity ||
           b.cards.cardsInHand<2 || b.potionCount<1 || int(b.potions[slot])+1!=wire || b.player.hasRelic<RelicId::TOY_ORNITHOPTER>())
            throw std::invalid_argument("Expired discard or potion");
        auto id=b.potions[slot];
        if(id!=Potion::GAMBLERS_BREW && id!=Potion::REGEN_POTION)throw std::invalid_argument("Unsupported hand potion");
        auto& q=b.actionQueue;
        if(q.size>=49)throw std::invalid_argument("No free queued-potion slot");
        int initial=q.size,pos=q.back;
        b.drinkPotion(slot);
        if(q.size!=initial+1 || b.inputState!=InputState::CARD_SELECT)throw std::runtime_error("Expected one deferred effect");
        q.arr[pos]=HeldDuringDiscard{std::move(q.arr[pos]),wire*6};
        ++env.steps;
    });
}
