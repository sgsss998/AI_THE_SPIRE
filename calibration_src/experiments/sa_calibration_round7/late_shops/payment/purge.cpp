#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using sts::env::Env;
namespace py=pybind11;
static void check(const Env& live,const Env& before){
    const auto& g=live.gc;const auto& b=before.gc;
    if(live.done()||before.done()||live.inBattle||before.inBattle||g.seed!=b.seed||g.floorNum!=b.floorNum||
       g.curRoom!=sts::Room::SHOP||b.screenState!=sts::ScreenState::SHOP_ROOM||g.screenState!=sts::ScreenState::CARD_SELECT||
       g.info.selectScreenType!=sts::CardSelectScreenType::REMOVE||g.gold+b.info.shop.removeCost!=b.gold||
       g.shopRemoveCount!=b.shopRemoveCount+1||g.deck.size()!=b.deck.size())
        throw std::invalid_argument("Expired store card removal");
}
PYBIND11_MODULE(_r7_shop_paid_purge,m){
    m.def("positions",[](const Env& e){
        const auto& g=e.gc;if(g.screenState!=sts::ScreenState::CARD_SELECT||g.info.selectScreenType!=sts::CardSelectScreenType::REMOVE)
            throw std::invalid_argument("No shop purge");
        std::vector<int> out;
        for(const auto& x:g.info.toSelectCards)out.push_back(x.deckIdx);
        return out;
    });
    m.def("bank",[](Env& live,const Env& before,bool paid){
        check(live,before);auto& g=live.gc;
        if(g.hasRelic(sts::RelicId::MAW_BANK))
            g.relics.getRelicValueRef(sts::RelicId::MAW_BANK)=paid?0:before.gc.relics.getRelicValue(sts::RelicId::MAW_BANK);
    });
    m.def("cancel",[](Env& live,const Env& before){
        check(live,before);auto& g=live.gc;const auto& b=before.gc;
        if(g.hasRelic(sts::RelicId::MAW_BANK))g.relics.getRelicValueRef(sts::RelicId::MAW_BANK)=b.relics.getRelicValue(sts::RelicId::MAW_BANK);
        g.gold=b.gold;g.shopRemoveCount=b.shopRemoveCount;g.info.shop.removeCost=b.info.shop.removeCost;
        g.info.selectScreenType=b.info.selectScreenType;g.info.toSelectCount=b.info.toSelectCount;
        g.info.toSelectCards=b.info.toSelectCards;g.info.haveSelectedCards=b.info.haveSelectedCards;
        g.regainControlAction=b.regainControlAction;g.screenState=b.screenState;
    });
}
