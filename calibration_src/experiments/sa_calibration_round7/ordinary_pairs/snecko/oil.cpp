#include <array>
#include <stdexcept>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
#include "combat/Actions.h"
using namespace sts;using sts::env::Env;
static constexpr int OIL=static_cast<int>(Potion::SNECKO_OIL)+1;
struct OilDraw {
    ActionFunction native;int amount;
    void operator()(BattleContext& b) const {native(b);}
};
struct OilCost {
    void operator()(BattleContext& b) const {
        for(int i=0;i<b.cards.cardsInHand;i++){
            auto& c=b.cards.hand[i];
            if(c.cost<0)continue;
            const auto rolled=b.cardRandomRng.random(3);
            if(rolled!=c.cost){c.cost=rolled;c.costForTurn=rolled;}
        }
    }
};
static void tag(BattleContext& b,int start){
    auto &q=b.actionQueue;
    auto& draw=q.arr[start];
    draw=OilDraw{std::move(draw),b.player.hasRelic<RelicId::SACRED_BARK>()?10:5};
    q.arr[(start+1)%50]=OilCost{};
}
struct PrepareOrdinaryOil {
    int slot;
    void operator()(BattleContext& b) const {
        auto& q=b.actionQueue;
        if(b.potions[slot]!=Potion::EMPTY_POTION_SLOT||q.size!=2+int(b.player.hasRelic<RelicId::TOY_ORNITHOPTER>()))
            throw std::runtime_error("Unexpected original draw/randomize action pair");
        tag(b,q.front);
    }
};
static auto words(const Random& r){return std::make_tuple(r.seed0,r.seed1,r.counter);}
PYBIND11_MODULE(_r7_snecko_costs,m){
    m.def("queue",[](const Env& e){
        std::array<int,50> out{};
        if(e.done()||!e.inBattle)return out;
        const auto& q=e.bc.actionQueue;
        for(int i=0;i<q.size;i++){
            const auto& action=q.arr[(q.front+i)%50];
            if(const auto* draw=action.target<OilDraw>())out[i]=OIL*6+(draw->amount==10?2:0);
            if(action.target<OilCost>())out[i]=OIL*6+1;
        }
        return out;
    });
    m.def("arm",[](Env& e,int step,int slot){
        auto& b=e.bc;
        if(e.steps!=step||e.done()||!e.inBattle||b.inputState!=InputState::PLAYER_NORMAL||slot<0||slot>=b.potionCapacity||
           b.potions[slot]!=Potion::SNECKO_OIL||!e.isValid(50+slot*5)||b.actionQueue.size)
            throw std::invalid_argument("Not the current ordinary Snecko Oil decision");
        b.addToTop(Action(PrepareOrdinaryOil{slot}));
    });
    m.def("disarm",[](Env& e){
        if(!e.inBattle)return;auto& q=e.bc.actionQueue;
        if(q.size&&q.arr[q.front].target<PrepareOrdinaryOil>())q.popFront();
    });
    m.def("enqueue",[](Env& e,int step,int slot){
        auto& b=e.bc;
        if(e.steps!=step||e.done()||!e.inBattle||b.inputState!=InputState::CARD_SELECT||slot<0||slot>=b.potionCapacity||
            b.potions[slot]!=Potion::EMPTY_POTION_SLOT||b.actionQueue.size+2>=50||b.player.hasRelic<RelicId::TOY_ORNITHOPTER>())
            throw std::invalid_argument("Unbound pending oil or hand selection");
        const int n=b.player.hasRelic<RelicId::SACRED_BARK>()?10:5;
        b.addToBot(Action(OilDraw{Actions::DrawCards(n).actFunc,n}));
        b.addToBot(Action(OilCost{}));
    });
    m.def("capacity",[](const Env& e){return e.inBattle&&!e.done()&&e.bc.actionQueue.size+2<50;});
    m.def("rng",[](const Env& e){return words(e.bc.cardRandomRng);});
}
