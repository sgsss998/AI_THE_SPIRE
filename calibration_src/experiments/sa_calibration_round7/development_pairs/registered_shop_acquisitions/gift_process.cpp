#include <pybind11/pybind11.h>
#include "env/Env.h"

PYBIND11_MODULE(_r7_gift_payment_random, m) {
    m.def("pay", [](sts::env::Env& e, int step, int slot, int item, int price,
                    std::uint64_t first, std::uint64_t second, bool pitch) {
        using namespace sts;
        auto& g=e.gc;
        auto& rng=g.mathUtilRng;
        if (e.inBattle || e.done() || e.steps!=step || g.curRoom!=Room::SHOP ||
            g.screenState!=ScreenState::SHOP_ROOM || slot<7 || slot>9 ||
            int(g.info.shop.relics[slot-7])!=item || price<=0 || g.info.shop.relicPrice(slot-7)!=price ||
            g.gold<price || g.hasRelic(RelicId::THE_COURIER) || rng.seed0!=first || rng.seed1!=second ||
            (!first && !second)) throw std::invalid_argument("Shop gift no longer matches its quote");
        const auto relic=RelicId(item);
        if (relic!=RelicId::CAULDRON && relic!=RelicId::ORRERY && relic!=RelicId::DOLLYS_MIRROR)
            throw std::invalid_argument("Unsupported paid gift type");
        if (pitch) rng.random();
        const int openCalls=relic==RelicId::DOLLYS_MIRROR ? g.deck.size() : 1;
        for (int i=0;i<openCalls;++i) rng.random();
        rng.random(2);rng.random(4);rng.randomBoolean();rng.random();
    });
}
