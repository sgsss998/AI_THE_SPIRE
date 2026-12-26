#pragma once
#include "env/Env.h"
#include <nlohmann/json.hpp>
#include <stdexcept>

namespace public_event {
using sts::Event;
using sts::env::Env;
using nlohmann::json;

inline json opening(const Env& env) {
    const auto& game = env.gc;
    if (env.inBattle || env.done() || game.screenState != sts::ScreenState::EVENT_SCREEN || game.ascension != 20)
        throw std::invalid_argument("outside reviewed A20 event page");
    json rows;
    switch (game.curEvent) {
    case Event::THE_CLERIC:
        rows = {{{"gold_cost",35},{"heal",game.info.hpAmount0}},{{"gold_cost",75},{"card_count",1}},json::object()};
        break;
    case Event::SHINING_LIGHT:
        rows = {{{"card_count",2},{"hp_loss",game.info.hpAmount0}},json::object()};
        break;
    case Event::BIG_FISH:
        rows = {{{"heal",game.info.hpAmount0}},{{"max_hp_delta",5}},json::object()};
        break;
    case Event::WORLD_OF_GOOP:
        // Vanilla prints this already-sampled price before input. Never advance an RNG.
        rows = {{{"hp_loss",11},{"gold_gain",75}},{{"gold_cost",game.info.goldLoss}}};
        break;
    default: throw std::invalid_argument("unreviewed event");
    }
    json slots=json::array();
    for (unsigned i=0; i<rows.size(); ++i) {
        if (env.isValid(sts::env::ACT_CHOOSE+i)) slots.push_back(i);
        else rows[i]=json::object();
    }
    return {{"options",rows},{"choice_slots",slots},{"phase",0}};
}
}
