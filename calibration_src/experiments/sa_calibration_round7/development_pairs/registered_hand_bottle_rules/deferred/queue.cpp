#include <array>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
using sts::env::Env;

struct HandPickerEffect {
    ActionFunction run;
    int code;
    void operator()(BattleContext& battle) const {run(battle);}
};

static bool applicable(const Env& e,int step,int slot,int wire,int count,int selected,bool spent){
    const auto& b=e.bc;
    if(!e.inBattle || e.done() || e.steps!=step || b.outcome!=Outcome::UNDECIDED ||
       b.inputState!=InputState::CARD_SELECT || b.potionCapacity!=2 ||
       slot<0 || slot>=b.potionCapacity || b.cards.cardsInHand!=count || count<=0 ||
       selected<0 || selected>count || b.actionQueue.size>47)return false;
    const auto id=static_cast<Potion>(wire-1);
    if(b.potions[slot]!=(spent?Potion::EMPTY_POTION_SLOT:id))return false;
    const auto task=b.cardSelectInfo.cardSelectTask;
    const bool toy=b.player.hasRelic<RelicId::TOY_ORNITHOPTER>();
    if(b.player.hasRelic<RelicId::SACRED_BARK>() || b.player.hasRelic<RelicId::MARK_OF_THE_BLOOM>())return false;
    if(id==Potion::GAMBLERS_BREW && !toy)return task==CardSelectTask::GAMBLE || task==CardSelectTask::SETUP;
    if(id==Potion::REGEN_POTION && !toy)return task==CardSelectTask::GAMBLE || task==CardSelectTask::EXHAUST_MANY;
    if(!toy || task!=CardSelectTask::DISCARD)return false;
    return id==Potion::ANCIENT_POTION || id==Potion::BLOCK_POTION || id==Potion::DEXTERITY_POTION ||
           id==Potion::ENERGY_POTION || id==Potion::STRENGTH_POTION;
}
PYBIND11_MODULE(_r7_hand_selection_delayed_drinks,m){
    m.def("allowed",[](const Env& e,int step,int slot,int wire,int count,int selected){
        return applicable(e,step,slot,wire,count,selected,false);
    });
    m.def("settle",[](Env& e,int step,int slot,int wire,int count,int selected){
        if(!applicable(e,step,slot,wire,count,selected,true))throw std::invalid_argument("Picker or consumed bottle changed");
        auto& b=e.bc;
        auto id=static_cast<Potion>(wire-1);
        if(id==Potion::GAMBLERS_BREW && count==selected)return;
        auto& q=b.actionQueue;
        int first=q.back,size=q.size;
        b.potions[slot]=id;
        ++b.potionCount;
        b.drinkPotion(slot);
        int expected=b.player.hasRelic<RelicId::TOY_ORNITHOPTER>()?2:1;
        if(q.size-size!=expected || b.inputState!=InputState::CARD_SELECT)throw std::runtime_error("Unexpected hand-potion effects");
        for(int k=0;k<expected;k++){
            auto& a=q.arr[(first+k)%50];
            // First is the potion's effect; second is the five-point heal from Toy Ornithopter.
            a=HandPickerEffect{std::move(a),k==0?wire*6:1024+wire};
        }
    });
    m.def("queue",[](const Env& e){
        std::array<int,50> result{};
        if(!e.inBattle || e.done())return result;
        const auto& q=e.bc.actionQueue;
        for(int k=0;k<q.size;k++){
            const auto* marked=q.arr[(q.front+k)%50].target<HandPickerEffect>();
            if(marked)result[k]=marked->code;
        }
        return result;
    });
}
