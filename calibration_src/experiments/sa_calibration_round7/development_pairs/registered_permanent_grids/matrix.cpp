#include <array>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "env/Env.h"
using namespace sts;
using namespace sts::env;

PYBIND11_MODULE(_r7_astro_matrix,m) {
    m.def("all",[](const Env& base,int advance) {
        std::vector<int> offered;
        for(const auto& row:base.gc.info.toSelectCards)offered.push_back(row.deckIdx);
        std::vector<std::vector<std::string>> output;
        for(const int a:offered)for(const int b:offered)for(const int c:offered) {
            if(a==b || a==c || b==c)continue;
            auto copy=std::make_unique<Env>(base);
            for(int n=0;n<advance;++n)copy->gc.miscRng.random(100);
            std::vector<std::string> row={std::to_string(a)+","+std::to_string(b)+","+std::to_string(c)};
            for(const int selected:std::array<int,3>{a,b,c}){
                int slot=0;
                for(const auto& item:copy->gc.info.toSelectCards) {
                    if(item.deckIdx==selected)break;
                    ++slot;
                }
                if(slot==copy->gc.info.toSelectCards.size() || !copy->isValid(81+slot) || !copy->step(81+slot))
                    throw std::runtime_error("Original permanent card slot became unavailable");
            }
            const auto& old=base.gc.deck.cards;const auto& deck=copy->gc.deck.cards;
            if(deck.size()!=old.size())throw std::runtime_error("Unexpected permanent deck length");
            int next=0;
            for(int i=0;i<old.size();++i) {
                if(i==a || i==b || i==c)continue;
                const auto& x=old[i];const auto& y=deck[next++];
                if(x.id!=y.id || x.upgraded!=y.upgraded || x.misc!=y.misc)throw std::runtime_error("Unselected card changed");
            }
            for(int j=deck.size()-3;j<deck.size();++j) {
                row.push_back(std::to_string(static_cast<int>(deck[j].id)));
                row.push_back(std::to_string(deck[j].upgraded));
            }
            auto& rng=copy->gc.miscRng;
            row.push_back(std::to_string(rng.seed0));row.push_back(std::to_string(rng.seed1));row.push_back(std::to_string(rng.counter));
            output.emplace_back(std::move(row));
        }
        return output;
    });
}
