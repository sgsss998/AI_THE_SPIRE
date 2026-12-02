#include <pybind11/pybind11.h>
#include "env/Env.h"

PYBIND11_MODULE(_r7_store_instant_relic_process, module) {
    module.def("consume",[](sts::env::Env& env, int step, int slot, int relic, int price,
                            std::uint64_t first, std::uint64_t second, bool pitch) {
        auto& game=env.gc;
        auto& rng=game.mathUtilRng;
        if (env.steps!=step || env.inBattle || env.done() || game.curRoom!=sts::Room::SHOP ||
            game.screenState!=sts::ScreenState::SHOP_ROOM || game.hasRelic(sts::RelicId::THE_COURIER) ||
            slot<7 || slot>9 || int(game.info.shop.relics[slot-7])!=relic || price<=0 ||
            game.info.shop.relicPrice(slot-7)!=price || game.gold<price ||
            rng.seed0!=first || rng.seed1!=second || (!first && !second))
            throw std::invalid_argument("Different shop relic or process");
        if (pitch) rng.random();
        rng.random(2); rng.random(4); rng.randomBoolean(); rng.random();
    });
}
