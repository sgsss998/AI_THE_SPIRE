#include <array>
#include <vector>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
using sts::env::Env;
using Row=std::array<int,7>;
struct MemoryBottle { ActionFunction operation;int code;void operator()(BattleContext& b)const{operation(b);} };
static Row row(const CardInstance& c){return {int(c.id)+1,c.uniqueId,c.upgraded,c.cost,c.costForTurn,c.freeToPlayOnce,c.specialData};}
static bool grid(const Env&e,int step){return e.inBattle && !e.done() && e.steps==step && e.bc.outcome==Outcome::UNDECIDED && e.bc.inputState==InputState::CARD_SELECT && e.bc.cardSelectInfo.cardSelectTask==CardSelectTask::LIQUID_MEMORIES_POTION && e.bc.cardSelectInfo.pickCount==1;}
static int operations(Potion p){switch(p){
case Potion::FLEX_POTION:return 2;
case Potion::FAIRY_POTION:return 0;
case Potion::STRENGTH_POTION:case Potion::COLORLESS_POTION:case Potion::GHOST_IN_A_JAR:case Potion::GAMBLERS_BREW:
case Potion::BLESSING_OF_THE_FORGE:case Potion::LIQUID_BRONZE:case Potion::CUNNING_POTION:case Potion::DUPLICATION_POTION:case Potion::EXPLOSIVE_POTION:return 1;
default:return -1;}}
PYBIND11_MODULE(_r7_full_liquid_grid,m){
 m.def("empty",[](const Env&e,int step){return grid(e,step) && !e.bc.actionQueue.size && !e.bc.cardQueue.size;});
 m.def("shown",[](const Env&e){std::array<int,50> codes{};if(e.inBattle && !e.done()){const auto&q=e.bc.actionQueue;for(int j=0;j<q.size;j++)if(const auto *op=q.arr[(q.front+j)%50].target<MemoryBottle>())codes[j]=op->code;}return codes;});
 m.def("take",[](Env&e,int step,int slot,int wire,bool drink,int target){
    if(!grid(e,step) || e.bc.potionCapacity!=2 || e.bc.potionCount!=1 || slot<0 || slot>=2 || int(e.bc.potions[slot])+1!=wire || e.bc.actionQueue.size || e.bc.cardQueue.size ||
        e.bc.player.hasRelic<RelicId::SACRED_BARK>() || e.bc.player.hasRelic<RelicId::TOY_ORNITHOPTER>())throw std::invalid_argument("Changed physical Liquid Memories grid");
    Potion kind=e.bc.potions[slot];int n=operations(kind);
    if(n<0 || (drink && (n==0 || (kind==Potion::GAMBLERS_BREW && !e.bc.cards.cardsInHand))))throw std::invalid_argument("Unregistered bottle effect");
    if(target>=0 && (!drink || kind!=Potion::EXPLOSIVE_POTION || target>=e.bc.monsters.monsterCount || !e.bc.monsters.arr[target].isTargetable()))throw std::invalid_argument("Incorrect blast target");
    Env next=e;auto&b=next.bc;auto&q=b.actionQueue;
    if(drink){int from=q.back;b.drinkPotion(slot,target<0?0:target);
        if(q.size!=n || b.inputState!=InputState::CARD_SELECT)throw std::runtime_error("Drink advanced the original grid");
        for(int j=0;j<n;j++){auto& fn=q.arr[(from+j)%50];fn=MemoryBottle{std::move(fn),wire*6+j};}
    }else b.discardPotion(slot);
    ++next.steps;e=std::move(next);
 });
 m.def("choose",[](Env&e,int step,int idx,int identity,bool queued){
    if(!grid(e,step) || idx<0 || idx>=e.bc.cards.discardPile.size() || e.bc.cards.discardPile[idx].uniqueId!=identity || !e.isValid(81+idx) || e.bc.cardQueue.size || (queued!=(e.bc.actionQueue.size>0)))
        throw std::invalid_argument("Changed discard occurrence");
    const auto&q=e.bc.actionQueue;for(int j=0;j<q.size;j++)if(!q.arr[(q.front+j)%50].target<MemoryBottle>())throw std::invalid_argument("Unregistered action behind memory");
    Env beforeEffect=e;beforeEffect.bc.actionQueue.clear();if(!beforeEffect.step(81+idx))throw std::runtime_error("Original selection did not execute");
    std::vector<Row> hand,discard;auto&c=beforeEffect.bc.cards;for(int i=0;i<c.cardsInHand;i++)hand.push_back(row(c.hand[i]));for(auto& card:c.discardPile)discard.push_back(row(card));
    Env next=e;if(!next.step(81+idx))throw std::runtime_error("Pending selection did not execute");if(next.steps!=step+1 || beforeEffect.steps!=next.steps)throw std::runtime_error("Card selection advanced incorrectly");
    e=std::move(next);return pybind11::make_tuple(hand,discard);
 });
}
