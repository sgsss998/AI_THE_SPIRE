// Tag queued public potion effects without changing their actual execution or priority.
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
#include <array>
#include <vector>
using namespace sts;
using namespace sts::env;

struct VisibleHandPotion {
    ActionFunction original;
    int code;
    void operator()(BattleContext &bc) const { original(bc); }
};

PYBIND11_MODULE(_r7_hand_select_belt, m) {
    m.def("queue", [](const Env &e) {
        std::array<int,50> out{};
        if (!e.inBattle || e.done()) return out;
        const auto &q=e.bc.actionQueue;
        for (int n=0;n<q.size;++n) {
            auto effect=q.arr[(q.front+n)%50].target<VisibleHandPotion>();
            if (effect) out[n]=effect->code;
        }
        return out;
    });
    m.def("autoplay", [](const Env &e) {
        std::vector<std::array<int,11>> rows;
        if (!e.inBattle || e.done()) return rows;
        const auto &q=e.bc.cardQueue;
        for (int n=0;n<q.size;++n) {
            const auto &a=q.arr[(q.frontIdx+n)%CardQueue::capacity];
            if (!a.autoplay) continue;
            const auto &c=a.card;
            const int flags=int(c.upgraded) | (int(c.freeToPlayOnce)<<1) | (int(c.retain)<<2);
            const int useFlags=int(a.isEndTurn) | (int(a.triggerOnUse)<<1) | (int(a.ignoreEnergyTotal)<<2)
                | (int(a.freeToPlay)<<3) | (int(a.cardFreeToPlayOnce)<<4) | (int(a.randomTarget)<<5)
                | (int(a.purgeOnUse)<<6) | (int(a.exhaustOnUse)<<7);
            rows.push_back({n,int(c.id)+1,c.uniqueId+1,c.specialData,c.cost,c.costForTurn,flags,
                            a.target+1,a.energyOnUse,useFlags,a.regretCardCount});
        }
        return rows;
    });
    m.def("apply", [](Env &e,int step,int task,int slot,int wire,bool drink) {
        auto &b=e.bc;
        if (e.done() || !e.inBattle || e.steps!=step || b.inputState!=InputState::CARD_SELECT ||
            int(b.cardSelectInfo.cardSelectTask)!=task || slot<0 || slot>=b.potionCapacity ||
            int(b.potions[slot])+1!=wire || b.potions[slot]==Potion::EMPTY_POTION_SLOT ||
            b.potions[slot]==Potion::INVALID || b.potionCount<1)
            throw std::invalid_argument("Potion is not in the requested hand decision");
        if (!drink) {b.discardPotion(slot); ++e.steps; return;}
        const auto id=b.potions[slot];
        if ((id!=Potion::EXPLOSIVE_POTION && id!=Potion::DISTILLED_CHAOS) ||
            b.player.hasRelic<RelicId::TOY_ORNITHOPTER>())
            throw std::invalid_argument("No tested deferred potion effect for this inventory");
        int count=id==Potion::EXPLOSIVE_POTION ? 1 : (b.player.hasRelic<RelicId::SACRED_BARK>() ? 6 : 3);
        auto &q=b.actionQueue;
        if (q.size+count>=50) throw std::invalid_argument("Not enough free potion queue positions");
        int start=q.back,old=q.size;
        std::vector<int> targets(count,-1);
        if (id==Potion::DISTILLED_CHAOS) {
            auto rng=b.cardRandomRng;
            for (auto &position:targets) position=b.monsters.getRandomMonsterIdxGameOrder(rng);
        }
        b.drinkPotion(slot);
        if (q.size!=old+count || b.inputState!=InputState::CARD_SELECT)
            throw std::runtime_error("Potion did not queue the expected number of effects");
        for (int j=0;j<count;++j) {
            auto &fn=q.arr[(start+j)%50];
            fn=VisibleHandPotion{std::move(fn),wire*6+targets[j]+1};
        }
        ++e.steps;
    });
}
