// Controlled engine-only fixture: explicit starting deck/encounter, then only
// Env::isValid + Env::step. Never assigns gameSlot/gameCount/monster HP/moves.
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
#include <nlohmann/json.hpp>
#include "env/Env.h"

using namespace sts;
using namespace sts::env;
using nlohmann::json;

static void require(bool ok, const char *why) {
    if (!ok) throw std::runtime_error(why);
}

static json snapshot(const Env &e) {
    json rows=json::array(), order=json::array();
    for (int i=0;i<e.bc.monsters.gameCount;++i)
        order.push_back(static_cast<int>(e.bc.monsters.gameSlot[i]));
    for (int i=0;i<e.bc.monsters.monsterCount;++i) {
        const auto &m=e.bc.monsters.arr[i];
        rows.push_back({{"sim_row",i},{"monster_id",monsterIdStrings[static_cast<int>(m.id)]},
                        {"hp",m.curHp},{"targetable",m.isTargetable()}});
    }
    return {{"turn",e.bc.turn},{"player_hp",e.bc.player.curHp},
            {"game_count",e.bc.monsters.gameCount},{"game_order_to_sim_row",order},
            {"sim_monster_count",e.bc.monsters.monsterCount},{"rows",rows}};
}

static int cardSlot(const Env &e, CardId card) {
    for (int i=0;i<e.bc.cards.cardsInHand;++i) if (e.bc.cards.hand[i].id==card) return i;
    throw std::runtime_error("required fixture card not in hand");
}

static void step(Env &e, int action, json &log) {
    const auto before=snapshot(e);
    require(e.isValid(action),"requested fixture action is not legal");
    require(e.step(action),"legal fixture action refused");
    log.push_back({{"action",action},{"legal_before",true},{"before",before},{"after",snapshot(e)}});
}

static void play(Env &e, CardId card, int target, json &log) {
    step(e,ACT_PLAY+5*cardSlot(e,card)+target,log);
}

int main() {
    try {
        Env e; e.record=false;
        e.reset(1,20,true,CharacterClass::SILENT);
        // Deliberate deck/encounter fixture; no natural-run claim.
        e.gc.deck=Deck();
        for (const auto card : {CardId::GRAND_FINALE,CardId::GRAND_FINALE,
                                CardId::MASTERFUL_STAB,CardId::MASTERFUL_STAB,CardId::MASTERFUL_STAB})
            e.gc.deck.obtainRaw(Card(card));
        e.gc.floorNum=16; e.gc.curRoom=Room::BOSS; e.gc.screenState=ScreenState::BATTLE;
        e.bc=BattleContext(); e.bc.init(e.gc,MonsterEncounter::SLIME_BOSS); e.inBattle=true;
        json log=json::array();
        const auto initial=snapshot(e);
        play(e,CardId::GRAND_FINALE,0,log);
        play(e,CardId::GRAND_FINALE,0,log);
        step(e,ACT_END_TURN,log);
        const auto afterBoss=snapshot(e);
        require(e.bc.monsters.arr[0].id==MonsterId::SPIKE_SLIME_L,"boss did not split");
        for(int n=0;n<3;++n) play(e,CardId::MASTERFUL_STAB,0,log);
        step(e,ACT_END_TURN,log);
        const auto afterLarge=snapshot(e);
        require(e.bc.monsters.arr[0].id==MonsterId::SPIKE_SLIME_M,"large slime did not split");

        int originalSlot=-1,simRow=-1;
        for(int i=0;i<e.bc.monsters.gameCount;++i) {
            const int row=e.bc.monsters.gameSlot[i];
            if(row>=0 && row!=i && i<e.bc.monsters.monsterCount &&
               e.bc.monsters.arr[row].isTargetable() && e.bc.monsters.arr[i].isTargetable()) {
                originalSlot=i; simRow=row; break;
            }
        }
        require(originalSlot>=0,"no two-legal-target wrong-identity counterexample");
        const int hand=cardSlot(e,CardId::MASTERFUL_STAB);
        Env correct=e,naive=e; json correctLog=json::array(),naiveLog=json::array();
        const int correctAction=ACT_PLAY+5*hand+simRow;
        const int naiveAction=ACT_PLAY+5*hand+originalSlot;
        step(correct,correctAction,correctLog); step(naive,naiveAction,naiveLog);
        require(correct.bc.monsters.arr[simRow].curHp < e.bc.monsters.arr[simRow].curHp,
                "mapped action did not damage selected creature");
        require(naive.bc.monsters.arr[simRow].curHp == e.bc.monsters.arr[simRow].curHp,
                "naive action unexpectedly damaged selected creature");
        require(naive.bc.monsters.arr[originalSlot].curHp < e.bc.monsters.arr[originalSlot].curHp,
                "naive action did not damage the other creature");
        std::cout<<json({{"schema","target-slot-binding-probe-v1"},{"fixture_seed",1},
            {"character","SILENT"},{"ascension",20},{"initial",initial},
            {"after_boss_split",afterBoss},{"after_large_split",afterLarge},
            {"legal_action_trace",log},{"branch_original_list_slot",originalSlot},
            {"branch_correct_sim_row",simRow},{"correct_branch",correctLog},{"naive_identity_branch",naiveLog},
            {"identity_mapping_counterexample",true},{"game_slot_written_by_probe",false},
            {"native_game_execution",false},{"native_list_maximum_proved",false},
            {"natural_full_run_reachability_proved",false},{"training_eligible",false}}).dump(2)<<'\n';
        return 0;
    } catch(const std::exception &e) {
        std::cout<<json({{"error",e.what()},{"identity_mapping_counterexample",false}}).dump()<<'\n';
        return 1;
    }
}
