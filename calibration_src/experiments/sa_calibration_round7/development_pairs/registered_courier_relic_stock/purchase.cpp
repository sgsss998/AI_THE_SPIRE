#include <pybind11/pybind11.h>
#include "env/Env.h"

PYBIND11_MODULE(_r7_courier_stock_receipt,m) {
    m.def("pay", [](sts::env::Env& env,int step,int slot,int face,int price,
                    std::uint64_t first,std::uint64_t second,bool audible) {
        using namespace sts;
        auto& game=env.gc;
        auto& rng=game.mathUtilRng;
        if (env.done() || env.inBattle || env.steps!=step || game.curRoom!=Room::SHOP ||
            game.screenState!=ScreenState::SHOP_ROOM || !game.hasRelic(RelicId::THE_COURIER) ||
            slot<7 || slot>9 || int(game.info.shop.relics[slot-7])!=face ||
            price<=0 || game.gold<price || game.info.shop.relicPrice(slot-7)!=price ||
            rng.seed0!=first || rng.seed1!=second || (!first && !second))
            throw std::invalid_argument("Expired physical Courier relic quote");
        if (audible) rng.random();
        if (static_cast<RelicId>(face)==RelicId::PEAR) {
            rng.random(2);
            // The displayed heal number and 18 vertical lines consume this same stream.
            for (int i=0;i<3+18*7;++i) rng.random();
        }
        rng.random(2);
        rng.random(4);
        rng.randomBoolean();
        rng.random();
        rng.random();
        rng.random();
    });
}
