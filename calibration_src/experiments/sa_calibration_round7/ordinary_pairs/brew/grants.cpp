#include <array>
#include <vector>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
#include "game/Game.h"

using namespace sts;
using sts::env::Env;
namespace py = pybind11;

struct GrantPotion {
    Potion potion;
    void operator()(BattleContext& battle) const { battle.obtainPotion(potion); }
};

static auto words(const Random& random) {
    return std::make_tuple(random.seed0, random.seed1, random.counter);
}

static auto planned(const Env& env, int step, int slot, bool consumed) {
    const auto& b=env.bc;
    if (env.done() || !env.inBattle || env.steps!=step || b.inputState!=InputState::CARD_SELECT ||
        slot<0 || slot>=b.potionCapacity || b.potionCapacity<1 || b.potionCapacity>5 ||
        b.potions[slot]!=(consumed?Potion::EMPTY_POTION_SLOT:Potion::ENTROPIC_BREW) ||
        b.actionQueue.size+b.potionCapacity>=50 || b.player.hasRelic<RelicId::TOY_ORNITHOPTER>()) {
        throw std::invalid_argument("Entropic Brew slot, hand decision or queue changed");
    }
    Random copy=b.potionRng;
    std::vector<int> wires;
    for (int n=0;n<b.potionCapacity;++n) {
        wires.push_back(int(returnRandomPotion(copy,b.player.cc,true))+1);
    }
    return std::make_tuple(words(b.potionRng),wires,words(copy));
}

PYBIND11_MODULE(_r7_delayed_potion_grants, m) {
    m.def("plan", [](const Env& e,int step,int slot){ return planned(e,step,slot,false); });
    m.def("enqueue", [](Env& e,int step,int slot,const std::vector<int>& wires,
                         const std::tuple<uint64_t,uint64_t,int>& initial) {
        auto& b=e.bc;
        const auto forecast=planned(e,step,slot,true);
        if (wires!=std::get<1>(forecast) || initial!=words(b.potionRng))
            throw std::invalid_argument("Potion stream changed during this decision");
        for (size_t i=0;i<wires.size();++i) {
            const auto potion=returnRandomPotion(b.potionRng,b.player.cc,true);
            b.addToBot(Action(GrantPotion{potion}));
        }
    });
    m.def("queue", [](const Env& e) {
        std::array<int,50> out{};
        if (!e.inBattle || e.done()) return out;
        const auto& q=e.bc.actionQueue;
        for (int i=0;i<q.size;++i) {
            const auto grant=q.arr[(q.front+i)%50].target<GrantPotion>();
            if (grant) out[i]=int(grant->potion)+1;
        }
        return out;
    });
    m.def("stream", [](const Env& e){return words(e.bc.potionRng);});
}
