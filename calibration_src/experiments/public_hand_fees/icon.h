#pragma once
#include <optional>
#include "env/Env.h"

namespace visible_hand_fee {

inline std::optional<int> icon(const sts::CardInstance& card, const sts::BattleContext& battle) {
    using namespace sts;
    if (card.cost <= -2 || (card.getType() == CardType::STATUS && card.id != CardId::SLIMED)
        || (getCardColor(card.id) == CardColor::CURSE && card.id != CardId::PRIDE))
        return std::nullopt;
    if (card.cost == -1) return -1;
    if (card.isFreeToPlay(battle)) return 0;
    if (card.costForTurn < 0) return std::nullopt;
    return card.costForTurn;
}

}  // namespace visible_hand_fee
