#include <pybind11/pybind11.h>
#include "env/Env.h"
using namespace sts;
using sts::env::Env;

PYBIND11_MODULE(_registered_calendar_queue, m) {
    m.def("victory_with_queued_regret", [](const Env &env, int step) {
        const auto &battle = env.bc;
        const auto &q = battle.cardQueue;
        if (q.size != 1 || q.frontIdx < 0 || q.frontIdx >= q.capacity || battle.cards.cardsInHand != 2)
            return false;
        const auto &queued = q.arr[q.frontIdx];
        const auto &regret = battle.cards.hand[0];
        const auto &pain = battle.cards.hand[1];
        return env.steps == step && !env.inBattle && battle.outcome == Outcome::PLAYER_VICTORY
            && battle.turn == 6 && battle.endTurnQueued && !battle.turnHasEnded
            && battle.actionQueue.size == 0 && battle.monsters.monstersAlive == 0
            && battle.curCardQueueItem.isEndTurn && !queued.isEndTurn && !queued.triggerOnUse && queued.regretCardCount == 2
            && regret.id == CardId::REGRET && queued.card.id == CardId::REGRET
            && queued.card.getUniqueId() == regret.getUniqueId() && pain.id == CardId::PAIN;
    });

    m.def("pending", [](const Env &env) {
        const auto &bc = env.bc;
        pybind11::list q,hand;
        for(int i=0;i<bc.cardQueue.size;++i){
            const auto &item=bc.cardQueue.arr[(bc.cardQueue.frontIdx+i)%bc.cardQueue.capacity];
            q.append(pybind11::make_tuple(int(item.card.id),item.card.getUniqueId(),item.isEndTurn,item.triggerOnUse,item.regretCardCount));
        }
        for(int i=0;i<bc.cards.cardsInHand;++i){
            const auto &card=bc.cards.hand[i];
            hand.append(pybind11::make_tuple(int(card.id),card.getUniqueId(),bool(card.isUpgraded())));
        }
        return pybind11::make_tuple(q,hand);
    });
}
