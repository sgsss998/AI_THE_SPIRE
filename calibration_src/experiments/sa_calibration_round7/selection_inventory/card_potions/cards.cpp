#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
using namespace sts::env;
struct DeferredCardPotion {
    ActionFunction original;
    int code;
    void operator()(BattleContext &c) const {original(c);}
};
PYBIND11_MODULE(_r7_hand_card_potions,m) {
    m.def("queue",[](const Env &e){
        std::array<int,50> out{};
        if (!e.inBattle || e.done()) return out;
        const auto &q=e.bc.actionQueue;
        for(int i=0;i<q.size;++i) {
            auto a=q.arr[(q.front+i)%50].target<DeferredCardPotion>();
            if(a) out[i]=a->code;
        }
        return out;
    });
    m.def("rng",[](const Env &e){const auto &r=e.bc.cardRandomRng;return std::make_tuple(r.seed0,r.seed1,r.counter);});
    m.def("cards",[](const Env &e){
        auto row=[](const CardInstance &c){return std::array<int,5>{int(c.id)+1,c.uniqueId,int(c.upgraded),c.cost,c.costForTurn};};
        std::vector<std::array<int,5>> hand,discard,draw;
        if (e.inBattle) {
            for(int j=0;j<e.bc.cards.cardsInHand;++j)hand.push_back(row(e.bc.cards.hand[j]));
            for(const auto &c:e.bc.cards.discardPile)discard.push_back(row(c));
            for(const auto &c:e.bc.cards.drawPile)draw.push_back(row(c));
        }
        return std::make_tuple(hand,discard,draw);
    });
    m.def("drink",[](Env &e,int step,int task,int slot,int wire){
        auto &b=e.bc;
        if(e.done() || !e.inBattle || e.steps!=step || b.inputState!=InputState::CARD_SELECT ||
           int(b.cardSelectInfo.cardSelectTask)!=task || slot<0 || slot>=b.potionCapacity || int(b.potions[slot])+1!=wire ||
           b.potionCount<1 || b.player.hasRelic<RelicId::TOY_ORNITHOPTER>())
            throw std::invalid_argument("Card potion or hand window changed");
        switch(b.potions[slot]){
            case Potion::BLESSING_OF_THE_FORGE:case Potion::POWER_POTION:case Potion::ATTACK_POTION:
            case Potion::SKILL_POTION:case Potion::COLORLESS_POTION:break;
            default:throw std::invalid_argument("Different card potion expected");
        }
        auto &q=b.actionQueue;int start=q.back,prior=q.size;
        if(prior>=49)throw std::invalid_argument("No room for deferred card effect");
        b.drinkPotion(slot);
        if(q.size!=prior+1 || b.inputState!=InputState::CARD_SELECT) throw std::runtime_error("Card effect unexpectedly resolved immediately");
        q.arr[start]=DeferredCardPotion{std::move(q.arr[start]),wire*6};++e.steps;
    });
}
