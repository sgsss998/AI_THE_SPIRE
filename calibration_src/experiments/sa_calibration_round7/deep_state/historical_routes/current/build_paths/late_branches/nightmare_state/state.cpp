#include <algorithm>
#include <array>
#include <stdexcept>
#include <string>
#include <vector>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"

using namespace sts;
namespace py=pybind11;

static void counts(int hand,int draw,int discard,int exhaust,int pending) {
    const std::array<int,5> sizes={hand,draw,discard,exhaust,pending};
    const std::array<int,5> limits={10,64,64,64,4};
    const std::array<const char*,5> names={"hand","draw","discard","exhaust","Nightmare queue"};
    for(size_t i=0;i<sizes.size();++i)
        if(sizes[i]<0 || sizes[i]>limits[i])
            throw std::overflow_error(std::string(names[i])+" size "+std::to_string(sizes[i])+
                " exceeds the supported card-instance range 0.."+std::to_string(limits[i]));
}

static std::array<int,206> observe(const env::Env &env,int step) {
    if(env.steps!=step || !env.inBattle || env.done())throw std::invalid_argument("Expected the current live battle");
    const auto &b=env.bc;const auto &c=b.cards;
    counts(c.cardsInHand,c.drawPile.size(),c.discardPile.size(),c.exhaustPile.size(),b.nightmares.size());
    std::array<int,206> values{};
    for(int i=0;i<c.cardsInHand;++i)values[i]=c.hand[i].specialData;
    std::vector<const CardInstance*> display;
    for(const auto &card:c.drawPile)display.push_back(&card);
    // Use the same displayed (id,upgrade) grouping as Env::observe.
    // Equal-face rows retain physical pile order, bottom first.
    if(env.leakControl!=1)
        std::stable_sort(display.begin(),display.end(),[](auto a,auto b){
            return std::tie(a->id,a->upgraded)<std::tie(b->id,b->upgraded);
        });
    for(size_t i=0;i<display.size();++i)values[10+i]=display[i]->specialData;
    for(int i=0;i<c.discardPile.size();++i)values[74+i]=c.discardPile[i].specialData;
    for(int i=0;i<c.exhaustPile.size();++i)values[138+i]=c.exhaustPile[i].specialData;
    for(size_t i=0;i<b.nightmares.size();++i)values[202+i]=b.nightmares[i].first.specialData;
    return values;
}

PYBIND11_MODULE(_r7_card_instance_values,m) {
    m.def("read",&observe);m.def("check_counts",&counts);
}
