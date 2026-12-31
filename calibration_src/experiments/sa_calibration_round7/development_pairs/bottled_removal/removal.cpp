#include <algorithm>
#include <array>
#include <memory>
#include <stdexcept>
#include <vector>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"

using namespace sts;
using sts::env::Env;
namespace py = pybind11;

enum class Reason { Fountain, Grid };
struct Before {
    Reason reason;
    int floor, count;
    uint64_t seed;
    std::vector<Card> cards;
    std::array<int,3> refs;
    std::vector<int> candidates;
    std::vector<int> expected_fountain;
};

static std::shared_ptr<Before> prepare(const Env& e) {
    const auto& g=e.gc;
    if (g.cc!=CharacterClass::SILENT || g.ascension!=20) return nullptr;
    bool fountain=g.screenState==ScreenState::EVENT_SCREEN && g.curEvent==Event::THE_DIVINE_FOUNTAIN;
    bool grid=g.screenState==ScreenState::CARD_SELECT && (g.info.selectScreenType==CardSelectScreenType::REMOVE ||
                                                          g.info.selectScreenType==CardSelectScreenType::BONFIRE_SPIRITS);
    if ((!fountain && !grid) || std::all_of(g.deck.bottleIdxs.begin(),g.deck.bottleIdxs.end(),[](int p){return p==-1;})) return nullptr;
    auto r=std::make_shared<Before>();r->reason=fountain?Reason::Fountain:Reason::Grid;
    r->floor=g.floorNum;r->seed=g.seed;r->count=grid?g.info.toSelectCount:0;
    r->cards.assign(g.deck.cards.begin(),g.deck.cards.end());r->refs=g.deck.bottleIdxs;
    for(int i=0;i<3;i++){
        int p=r->refs[i];
        if(p!=-1 && (p<0 || p>=g.deck.size() || static_cast<int>(r->cards[p].getType())!=i)) return nullptr;
    }
    if(fountain){
        for(int p=0;p<g.deck.size();p++){
            const auto& c=r->cards[p];
            if(c.getType()==CardType::CURSE && c.canTransform())r->expected_fountain.push_back(p);
        }
    } else {
        for(const auto& c:g.info.toSelectCards)r->candidates.push_back(c.deckIdx);
        for(const auto& c:g.info.haveSelectedCards)r->candidates.push_back(c.deckIdx);
    }
    return r;
}

static bool settle(Env& env,const Before& r){
    auto& g=env.gc;auto& deck=g.deck;
    const int removed=int(r.cards.size())-deck.size();
    if(g.seed!=r.seed || g.floorNum!=r.floor || removed<=0)return false;
    std::vector<int> deleted;
    if(r.reason==Reason::Fountain){
        deleted=r.expected_fountain;
    } else {
        if(r.count!=removed || static_cast<int>(g.info.haveSelectedCards.size())!=removed)return false;
        for(const auto& c:g.info.haveSelectedCards){
            int pos=c.deckIdx;
            if(pos<0 || pos>=static_cast<int>(r.cards.size()) || r.cards[pos]!=c.card ||
               std::find(r.candidates.begin(),r.candidates.end(),pos)==r.candidates.end())return false;
            deleted.push_back(pos);
        }
        std::sort(deleted.begin(),deleted.end());
    }
    if(removed!=static_cast<int>(deleted.size()) || std::adjacent_find(deleted.begin(),deleted.end())!=deleted.end())return false;
    std::array<int,3> wanted=r.refs;
    int cursor=0;
    for(int i=0;i<static_cast<int>(r.cards.size());i++){
        if(std::binary_search(deleted.begin(),deleted.end(),i)){
            if(std::find(r.refs.begin(),r.refs.end(),i)!=r.refs.end())return false;
            continue;
        }
        if(cursor>=deck.size() || deck.cards[cursor]!=r.cards[i])return false;
        for(int slot=0;slot<3;slot++)if(r.refs[slot]==i)wanted[slot]=cursor;
        cursor++;
    }
    if(cursor!=deck.size() || deck.bottleIdxs==wanted)return false;
    // A stale pointer can be only the old index or an intermediate index during multiple removals.
    for(int slot=0;slot<3;slot++){
        int current=deck.bottleIdxs[slot];
        if(current<wanted[slot] || current>r.refs[slot])throw std::logic_error("Unexpected bottle change during removal");
    }
    deck.bottleIdxs=wanted;
    return true;
}
PYBIND11_MODULE(_r7_bottled_permanent_removal,m){
    py::class_<Before,std::shared_ptr<Before>>(m,"Before");
    m.def("prepare",&prepare);m.def("settle",&settle);
    m.def("references",[](const Env& e){return e.gc.deck.bottleIdxs;});
}
