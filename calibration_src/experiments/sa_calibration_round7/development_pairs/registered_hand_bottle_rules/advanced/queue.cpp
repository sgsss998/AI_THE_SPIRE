#include <array>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
using sts::env::Env;

struct HeldCardPotion {
    ActionFunction run;
    int code;
    void operator()(BattleContext& b) const {run(b);}
};

static int effects(Potion id) {
    switch(id){
    case Potion::SNECKO_OIL:
    case Potion::SPEED_POTION:return 2;
    case Potion::GHOST_IN_A_JAR:
    case Potion::BLESSING_OF_THE_FORGE:
    case Potion::ATTACK_POTION:
    case Potion::POWER_POTION:
    case Potion::WEAK_POTION:return 1;
    default:return 0;
    }
}

static bool guard(const Env& e,int step,int slot,int wire,int count,int picked,int target,bool spent){
    const auto& b=e.bc;const auto id=static_cast<Potion>(wire-1);
    if(!e.inBattle || e.done() || e.steps!=step || b.outcome!=Outcome::UNDECIDED || b.inputState!=InputState::CARD_SELECT ||
       b.cardSelectInfo.cardSelectTask!=CardSelectTask::DISCARD || b.potionCapacity!=2 || slot<0 || slot>=2 ||
       b.cards.cardsInHand!=count || picked<0 || picked>count || count<1 || !effects(id) || b.actionQueue.size>46 ||
       !b.player.hasRelic<RelicId::TOY_ORNITHOPTER>() || b.player.hasRelic<RelicId::SACRED_BARK>() ||
       b.player.hasRelic<RelicId::MARK_OF_THE_BLOOM>() || b.potions[slot]!=(spent?Potion::EMPTY_POTION_SLOT:id))return false;
    if(id==Potion::WEAK_POTION)return b.monsters.monsterCount==1 && target==0 && b.monsters.arr[0].isTargetable();
    return target==-1;
}
PYBIND11_MODULE(_r7_toy_card_bottle,m){
    m.def("allowed",[](const Env& e,int step,int slot,int wire,int count,int picked,int target){
        return guard(e,step,slot,wire,count,picked,target,false);
    });
    m.def("settle",[](Env& e,int step,int slot,int wire,int count,int picked,int target){
        if(!guard(e,step,slot,wire,count,picked,target,true))throw std::invalid_argument("Held card potion changed");
        auto& b=e.bc;auto& q=b.actionQueue;auto id=static_cast<Potion>(wire-1);const int first=q.back,size=q.size;
        b.potions[slot]=id;++b.potionCount;
        b.drinkPotion(slot,target<0?0:target);
        int n=effects(id);
        if(q.size-size!=n+1 || b.inputState!=InputState::CARD_SELECT)throw std::runtime_error("Unexpected toy potion effects");
        for(int k=0;k<=n;k++){
            auto& a=q.arr[(first+k)%50];
            const int healCode=id==Potion::BLESSING_OF_THE_FORGE?wire*6+1:1024+wire;
            const int code=k==n?healCode:wire*6+(target<0?k:target+1);
            a=HeldCardPotion{std::move(a),code};
        }
    });
    m.def("queue",[](const Env& e){
        std::array<int,50> result{};
        if(!e.inBattle || e.done())return result;
        const auto& q=e.bc.actionQueue;
        for(int k=0;k<q.size;k++){
            const auto* p=q.arr[(q.front+k)%50].target<HeldCardPotion>();
            if(p)result[k]=p->code;
        }
        return result;
    });
}
