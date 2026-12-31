#include <pybind11/pybind11.h>
#include "env/Env.h"

PYBIND11_MODULE(_r7_courier_colorless_purchase, module) {
    module.def("consume", [](sts::env::Env& env, int step, int slot, int face, int price,
                             std::uint64_t first, std::uint64_t second, bool audible) {
        auto& game = env.gc;
        auto& rng = game.mathUtilRng;
        if (env.steps != step || env.done() || env.inBattle || game.curRoom != sts::Room::SHOP ||
            game.screenState != sts::ScreenState::SHOP_ROOM || !game.hasRelic(sts::RelicId::THE_COURIER) ||
            (slot != 5 && slot != 6) || game.info.shop.cardPrice(slot) != price || price <= 0 ||
            game.gold < price || int(game.info.shop.cards[slot].id) != face ||
            first != rng.seed0 || second != rng.seed1 || (!first && !second))
            throw std::invalid_argument("Expired physical colorless purchase");
        if (audible) rng.random();
        rng.random();
        rng.random(2);
        rng.random(4);
        rng.randomBoolean();
        rng.random();
    });
}
