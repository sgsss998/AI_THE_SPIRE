#include <array>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
using sts::env::Env;

struct PickerPotionAction {
    ActionFunction original;
    int code;
    void operator()(BattleContext &bc) const {original(bc);}
};
static int operations(Potion p) {
    switch(p){
        case Potion::FLEX_POTION:return 2;
        case Potion::FAIRY_POTION:return 0;
        case Potion::BLOCK_POTION:case Potion::ANCIENT_POTION:case Potion::LIQUID_BRONZE:
        case Potion::DUPLICATION_POTION:case Potion::STRENGTH_POTION:case Potion::REGEN_POTION:
        case Potion::WEAK_POTION:case Potion::FEAR_POTION:case Potion::SWIFT_POTION:case Potion::EXPLOSIVE_POTION:
        case Potion::FIRE_POTION:case Potion::ENERGY_POTION:
        case Potion::POWER_POTION:case Potion::COLORLESS_POTION:case Potion::SKILL_POTION:
        case Potion::BLESSING_OF_THE_FORGE:case Potion::GAMBLERS_BREW:case Potion::LIQUID_MEMORIES:return 1;
        default:return -1;
    }
}
static bool isPicker(CardSelectTask task) {
    return task==CardSelectTask::WARCRY || task==CardSelectTask::FORETHOUGHT || task==CardSelectTask::NIGHTMARE ||
           task==CardSelectTask::SECRET_WEAPON || task==CardSelectTask::SECRET_TECHNIQUE;
}
PYBIND11_MODULE(_r7_card_picker_inventory,m) {
    m.def("use",[](Env &env,int step,int task,int slot,int wire,bool drink,int target){
        const auto &b=env.bc;auto id=static_cast<Potion>(wire-1);
        if(env.done() || !env.inBattle || env.steps!=step || b.outcome!=Outcome::UNDECIDED || b.inputState!=InputState::CARD_SELECT ||
           task!=int(b.cardSelectInfo.cardSelectTask) || !isPicker(b.cardSelectInfo.cardSelectTask) || b.potionCapacity!=2 ||
           slot<0 || slot>=2 || b.potions[slot]!=id || b.potionCount<1 || operations(id)<0 ||
           b.player.hasRelic<RelicId::SACRED_BARK>() || b.player.hasRelic<RelicId::TOY_ORNITHOPTER>() ||
           (drink && (operations(id)==0 || b.actionQueue.size+operations(id)>=50)))throw std::invalid_argument("Wrong picker, bottle, or effect");
        const bool aimed=drink && (id==Potion::WEAK_POTION || id==Potion::FEAR_POTION || id==Potion::FIRE_POTION ||
            (id==Potion::EXPLOSIVE_POTION && target>=0));
        if(aimed ? (target<0 || target>=b.monsters.monsterCount || !b.monsters.arr[target].isTargetable()) : target!=-1)
            throw std::invalid_argument("Missing, retired, or unexpected target");
        Env next=env;auto &battle=next.bc;auto &q=battle.actionQueue;int first=q.back,previous=q.size;
        if(drink){
            battle.drinkPotion(slot,aimed?target:0);
            if(q.size!=previous+operations(id) || battle.inputState!=InputState::CARD_SELECT)throw std::runtime_error("Potion disturbed pending picker");
            for(int j=0;j<operations(id);j++){
                auto &fn=q.arr[(first+j)%50];fn=PickerPotionAction{std::move(fn),wire*6+(aimed && id!=Potion::EXPLOSIVE_POTION?target+1:j)};
            }
        }else battle.discardPotion(slot);
        ++next.steps;env=std::move(next);
    });
    m.def("queue",[](const Env &env){
        std::array<int,50> answer{};
        if(env.inBattle && !env.done()){
            const auto &q=env.bc.actionQueue;
            for(int i=0;i<q.size;++i){const auto *item=q.arr[(q.front+i)%50].target<PickerPotionAction>();if(item)answer[i]=item->code;}
        }
        return answer;
    });
}
