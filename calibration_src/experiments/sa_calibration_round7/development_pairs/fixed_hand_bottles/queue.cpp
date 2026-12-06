#include <array>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
using sts::env::Env;
struct PickerPotion {
    ActionFunction effect;
    int code;
    void operator()(BattleContext& battle) const {effect(battle);}
};

static bool available(const Env& e,int step,int slot,int wire,int count,int selected,bool consumed){
    const auto& b=e.bc;
    if(!e.inBattle || e.done() || e.steps!=step || b.inputState!=InputState::CARD_SELECT ||
        slot<0 || slot>=b.potionCapacity || b.cards.cardsInHand!=count || count<=0 ||
        selected<0 || selected>count || b.player.hasRelic<RelicId::TOY_ORNITHOPTER>() ||
        b.actionQueue.size>=49)return false;
    auto id=static_cast<Potion>(wire-1);
    if(b.potions[slot]!=(consumed?Potion::EMPTY_POTION_SLOT:id))return false;
    auto task=b.cardSelectInfo.cardSelectTask;
    return (id==Potion::GAMBLERS_BREW && task==CardSelectTask::EXHAUST_MANY) ||
           (id==Potion::REGEN_POTION && task==CardSelectTask::RETAIN);
}

PYBIND11_MODULE(_r7_picker_bottle_queue,m){
    m.def("available",[](const Env& e,int step,int slot,int wire,int count,int selected){
        return available(e,step,slot,wire,count,selected,false);
    });
    m.def("queue",[](const Env& e){
        std::array<int,50> out{};
        if(!e.inBattle || e.done())return out;
        const auto& q=e.bc.actionQueue;
        for(int i=0;i<q.size;i++){
            const auto* tag=q.arr[(q.front+i)%50].target<PickerPotion>();
            if(tag)out[i]=tag->code;
        }
        return out;
    });
    m.def("exhaust",[](const Env& e){
        std::vector<std::array<int,7>> result;
        for(const auto& c:e.bc.cards.exhaustPile)
            result.push_back({int(c.id)+1,c.uniqueId,c.upgraded,c.cost,c.costForTurn,c.freeToPlayOnce,c.specialData});
        return result;
    });
    m.def("position",[](const Env& e){
        const auto& b=e.bc;
        return std::make_tuple(b.player.block,b.player.energy,b.turn,b.player.getStatus<PS::REGEN>());
    });
    // The public parent has already removed the exact bottle and advanced one command.
    m.def("settle",[](Env& e,int step,int slot,int wire,int count,int selected){
        auto& b=e.bc;
        if(!available(e,step,slot,wire,count,selected,true))
            throw std::invalid_argument("The confirmed card selection or belt slot changed");
        auto id=static_cast<Potion>(wire-1);
        if(id==Potion::GAMBLERS_BREW && count==selected)return;
        // Native drinking checks the displayed hand, whose selected cards are stored separately.
        b.potions[slot]=id;
        ++b.potionCount;
        auto& q=b.actionQueue;
        int pos=q.back,old=q.size;
        b.drinkPotion(slot);
        if(q.size!=old+1 || b.inputState!=InputState::CARD_SELECT)
            throw std::runtime_error("Expected one deferred potion effect");
        q.arr[pos]=PickerPotion{std::move(q.arr[pos]),wire*6};
    });
}
