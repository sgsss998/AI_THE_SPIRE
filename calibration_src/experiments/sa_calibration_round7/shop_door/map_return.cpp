#include <stdexcept>
#include <vector>

#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include "env/Env.h"

namespace {
using sts::Room;
using sts::ScreenState;
using sts::env::Env;

std::vector<int> shopStock(const Env& env) {
    const auto& game = env.gc;
    if (env.inBattle || env.done() || game.curRoom != Room::SHOP || game.act != 1
        || game.curMapNodeY < 0 || game.curMapNodeY >= 14) {
        return {};
    }
    const auto& shop = game.info.shop;
    std::vector<int> key = {game.floorNum, game.curMapNodeX, game.curMapNodeY, shop.removeCost};
    for (int slot = 0; slot < 7; ++slot) {
        int price = shop.cardPrice(slot);
        key.push_back(price);
        if (price >= 0) {
            key.push_back(static_cast<int>(shop.cards[slot].id));
            key.push_back(shop.cards[slot].upgraded);
        }
    }
    for (int slot = 0; slot < 3; ++slot) {
        key.push_back(shop.relicPrice(slot));
        key.push_back(static_cast<int>(shop.relics[slot]));
        key.push_back(shop.potionPrice(slot));
        key.push_back(static_cast<int>(shop.potions[slot]));
    }
    return key;
}
}  // namespace

PYBIND11_MODULE(_r7_shop_room_map, module) {
    module.def("stock", shopStock);
    module.def("reopen", [](Env& env, int step, const std::vector<int>& stock) {
        if (stock.empty() || env.steps != step || env.gc.screenState != ScreenState::MAP_SCREEN
            || shopStock(env) != stock || env.gc.regainControlAction == nullptr) {
            throw std::invalid_argument("The current map is not over the same merchant");
        }
        env.gc.screenState = ScreenState::SHOP_ROOM;
        ++env.steps;
    });
}
