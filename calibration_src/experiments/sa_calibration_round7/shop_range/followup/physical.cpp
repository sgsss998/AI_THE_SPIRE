#include <pybind11/pybind11.h>
#include "env/Env.h"

namespace py = pybind11;
using sts::env::Env;
PYBIND11_MODULE(_r7_store_origin, m) {
    m.def("streams", [](const Env& e) {
        auto state = [](const sts::Random& r){ return py::make_tuple(r.seed0, r.seed1, r.counter); };
        return py::make_tuple(state(e.gc.potionRng),state(e.gc.miscRng));
    });
    m.def("cancel_purge", [](Env& live, const Env& shelf) {
        auto& g=live.gc;
        const auto& old=shelf.gc;
        if(live.done() || shelf.done() || live.inBattle || shelf.inBattle || g.seed!=old.seed
           || g.curRoom!=sts::Room::SHOP || g.curRoom!=old.curRoom || g.floorNum!=old.floorNum || g.act!=old.act
           || old.screenState!=sts::ScreenState::SHOP_ROOM || g.screenState!=sts::ScreenState::CARD_SELECT
           || g.info.selectScreenType!=sts::CardSelectScreenType::REMOVE || !g.info.haveSelectedCards.empty()
           || g.info.toSelectCount!=1 || g.info.shop.removeCost!=-1 || old.info.shop.removeCost<=0
           || g.gold+old.info.shop.removeCost!=old.gold || g.shopRemoveCount!=old.shopRemoveCount+1
           || g.deck.size()!=old.deck.size() || g.curHp!=old.curHp || g.maxHp!=old.maxHp
           || g.hasRelic(sts::RelicId::MAW_BANK)) throw std::invalid_argument("Expired shop purge");
        // The original debits only on confirmation. Undo the internal reservation,
        // keeping any actual potion discards made while the list was open.
        g.gold=old.gold;
        g.shopRemoveCount=old.shopRemoveCount;
        g.info.shop.removeCost=old.info.shop.removeCost;
        g.info.selectScreenType=old.info.selectScreenType;
        g.info.toSelectCount=old.info.toSelectCount;
        g.info.toSelectCards=old.info.toSelectCards;
        g.info.haveSelectedCards=old.info.haveSelectedCards;
        g.regainControlAction=old.regainControlAction;
        g.screenState=old.screenState;
    });
}
