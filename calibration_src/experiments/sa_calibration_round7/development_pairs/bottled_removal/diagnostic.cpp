#include <stdexcept>
#include <vector>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
using sts::env::Env;
namespace py=pybind11;
static void open(Env& e,int task,int n,bool duplicate,bool three){
    auto& g=e.gc;auto& d=g.deck;
    if(g.floorNum!=11 || d.bottleIdxs[1]!=15 || d.cards[15].id!=CardId::BLADE_DANCE)throw std::runtime_error("Wrong historical clone");
    if(duplicate){
        const auto card=d.cards[15];int old=d.size();d.obtain(g,card,1);
        if(d.size()!=old+1 || card!=d.cards[old])throw std::logic_error("Duplicate test card was not appended");
        for(int i=old;i>1;i--)d.cards[i]=d.cards[i-1];
        d.cards[1]=card;++d.bottleIdxs[1];
    }
    if(three){
        int pos=d.size();d.obtain(g,CardId::FOOTWORK,1);d.bottleCard(pos,CardType::POWER);
        d.bottleCard(3,CardType::ATTACK);
    }
    // Only this diagnostic clone navigates directly to the native selector.
    g.regainControlAction=[](GameContext& gc){gc.screenState=ScreenState::MAP_SCREEN;};
    g.openCardSelectScreen(static_cast<CardSelectScreenType>(task),n);
}
static void choose_position(Env& e,int pos){
    auto& g=e.gc;int j=0;
    for(const auto& c:g.info.toSelectCards){if(c.deckIdx==pos){g.chooseSelectCardScreenOption(j);return;}j++;}
    throw std::runtime_error("Target not physically selectable in native grid");
}
static std::vector<std::array<int,4>> cards(const Env& e){
    std::vector<std::array<int,4>> out;
    for(const auto& c:e.gc.deck.cards)out.push_back({static_cast<int>(c.id),c.upgraded,c.misc,static_cast<int>(c.getType())});
    return out;
}
PYBIND11_MODULE(_r7_bottled_deletion_controls,m){m.def("open",&open);m.def("choose",&choose_position);m.def("cards",&cards);}
