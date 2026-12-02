// Controlled, engine-only reachability fixture. Never writes bottleIdxs, a
// bottled flag, RNG state or hidden draw order. Rewards and selections use Env.
#include <algorithm>
#include <array>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
#include <nlohmann/json.hpp>
#include "env/Env.h"

using namespace sts;
using namespace sts::env;
using nlohmann::json;

static void require(bool ok, const char *reason) {
    if (!ok) throw std::runtime_error(reason);
}
static std::vector<float> observation(const Env &e) {
    std::vector<float> out(OBS_SIZE); e.observe(out.data()); return out;
}
static std::array<std::uint8_t,N_ACTIONS> actionMask(const Env &e) {
    std::array<std::uint8_t,N_ACTIONS> out{}; e.mask(out.data()); return out;
}
static std::vector<int> publicHand(const Env &e) {
    std::vector<int> out;
    for (int i=0;i<e.bc.cards.cardsInHand;++i) out.push_back(static_cast<int>(e.bc.cards.hand[i].id));
    return out;
}
static int choiceFor(const Env &e, CardId card) {
    for (int i=0;i<e.gc.info.toSelectCards.size();++i)
        if (e.gc.info.toSelectCards[i].card.getId()==card) return i;
    throw std::runtime_error("desired public bottle choice absent");
}
static std::vector<int> continueSameActions(Env &a, Env &b) {
    std::vector<int> actions;
    for (int n=0;n<4 && !a.inBattle;++n) {
        require(!b.inBattle,"branches enter combat at different boundaries");
        const auto ma=actionMask(a),mb=actionMask(b);
        require(ma==mb,"continuation masks differ before combat");
        int action=-1;
        for (int i=ACT_CHOOSE;i<ACT_CONFIRM;++i) if (ma[i]) {action=i;break;}
        require(action>=0,"no legal continuation to first combat");
        require(a.step(action)&&b.step(action),"legal continuation refused");
        actions.push_back(action);
    }
    require(a.inBattle&&b.inBattle,"combat not reached within fixture bound");
    return actions;
}

static json oneCase(const char *name, RelicId relic, CardType type, CardId first, CardId second,
                    bool withObservations) {
    for (std::uint64_t seed=1;seed<=64;++seed) {
        Env initial; initial.record=false;
        // Existing public startCards fixture option. This is not a claimed
        // naturally played acquisition trajectory or a native-game test.
        initial.reset(seed,20,true,CharacterClass::SILENT,{first,second},false);
        require(initial.gc.relicCanSpawn(relic,false),"bottle cannot spawn for fixture deck");
        require(!initial.gc.hasRelic(relic),"fixture unexpectedly already owns bottle");
        require(initial.gc.deck.bottleIdxs[static_cast<int>(type)]==-1,"fixture already has binding");
        // A controlled reward with the real acquisition / selection codepath.
        initial.gc.curRoom=Room::TREASURE;
        initial.gc.regainControlAction=[](GameContext &g){g.screenState=ScreenState::MAP_SCREEN;};
        initial.gc.openCombatRewardScreen(Rewards(relic),false);
        require(initial.isValid(ACT_CHOOSE),"relic acquisition action illegal");
        require(initial.step(ACT_CHOOSE),"relic acquisition failed");
        require(initial.gc.hasRelic(relic),"relic acquisition did not grant actual relic");
        require(initial.gc.screenState==ScreenState::CARD_SELECT &&
                initial.gc.info.selectScreenType==CardSelectScreenType::BOTTLE,"not actual bottle selection");
        const auto firstSlot=choiceFor(initial,first),secondSlot=choiceFor(initial,second);
        require(firstSlot!=secondSlot,"two choices are the same slot");
        const int firstDeck=initial.gc.info.toSelectCards[firstSlot].deckIdx;
        const int secondDeck=initial.gc.info.toSelectCards[secondSlot].deckIdx;
        Env a=initial,b=initial;
        const bool cloneEqual=observation(a)==observation(b)&&actionMask(a)==actionMask(b);
        require(cloneEqual,"initial clones differ");
        const int actionA=ACT_CHOOSE+firstSlot,actionB=ACT_CHOOSE+secondSlot;
        require(a.isValid(actionA)&&b.isValid(actionB),"bottle choice not legal");
        require(a.step(actionA)&&b.step(actionB),"bottle choice failed");
        require(!a.inBattle&&!b.inBattle,"choice unexpectedly starts combat");
        require(a.gc.hasRelic(relic)&&b.gc.hasRelic(relic),"bottle lost after selection");
        require(a.gc.deck.bottleIdxs[static_cast<int>(type)]==firstDeck &&
                b.gc.deck.bottleIdxs[static_cast<int>(type)]==secondDeck,"native binding did not follow choices");
        const auto oa=observation(a),ob=observation(b);
        const auto ma=actionMask(a),mb=actionMask(b);
        require(oa==ob && ma==mb,"binding already represented in base or mask");
        const auto continuation=continueSameActions(a,b);
        auto ha=publicHand(a),hb=publicHand(b),sa=ha,sb=hb;
        std::sort(sa.begin(),sa.end());std::sort(sb.begin(),sb.end());
        require(std::find(ha.begin(),ha.end(),static_cast<int>(first))!=ha.end(),"first bottled card missing from hand");
        require(std::find(hb.begin(),hb.end(),static_cast<int>(second))!=hb.end(),"second bottled card missing from hand");
        if (sa==sb) continue; // bounded fixture seed selection, not a win-rate claim
        json result={{"name",name},{"seed",seed},{"ascension",20},{"character","SILENT"},
            {"relic_id",static_cast<int>(relic)},{"selected_card_ids",{static_cast<int>(first),static_cast<int>(second)}},
            {"selected_public_choice_slots",{firstSlot,secondSlot}},{"selected_deck_slots_audit_only",{firstDeck,secondDeck}},
            {"choice_actions",{actionA,actionB}},{"acquire_action",ACT_CHOOSE},{"choices_legal",true},
            {"actual_relic_in_both_branches",true},{"binding_changed_via_real_choice",true},
            {"initial_clone_base_and_mask_equal",cloneEqual},{"outside_combat_base_identical",oa==ob},
            {"outside_combat_mask_identical",ma==mb},{"same_continuation_actions",continuation},
            {"opening_hand_ids_a",ha},{"opening_hand_ids_b",hb},{"opening_hand_multisets_differ",sa!=sb},
            {"next_combat_both_bottled_cards_present_in_own_hand",true},{"hidden_draw_order_exported",false},
            {"omission_demonstrated",true}};
        if (withObservations) {result["outside_combat_base_a"]=oa;result["outside_combat_base_b"]=ob;}
        return result;
    }
    throw std::runtime_error("no distinct public opening-hand multiset within 64 fixture seeds");
}

int main(int argc,char **argv) {
    try {
        const bool full=argc==2&&std::string(argv[1])=="--observations";
        require(argc==1||full,"unexpected argument");
        json cases=json::array();
        cases.push_back(oneCase("Bottled Flame",RelicId::BOTTLED_FLAME,CardType::ATTACK,
                                 CardId::DASH,CardId::DAGGER_THROW,full));
        cases.push_back(oneCase("Bottled Lightning",RelicId::BOTTLED_LIGHTNING,CardType::SKILL,
                                 CardId::BACKFLIP,CardId::ACROBATICS,full));
        cases.push_back(oneCase("Bottled Tornado",RelicId::BOTTLED_TORNADO,CardType::POWER,
                                 CardId::FOOTWORK,CardId::NOXIOUS_FUMES,full));
        std::cout<<json({{"schema","bottle-binding-gap-probe-v1"},{"upstream_commit","482b3ef29c93746ada7d6fd0fd16885d7cc30b1f"},
            {"base_observation_version",OBS_VERSION},{"base_dimension",OBS_SIZE},{"cases",cases},
            {"fixture_scope","controlled public starting cards and bottle reward; real Env acquisition, selection and continuation"},
            {"native_game_execution",false},{"natural_full_run_reachability_proved",false},
            {"training_eligible",false}}).dump(2)<<'\n';
        return 0;
    } catch(const std::exception &e) {
        std::cout<<json({{"error",e.what()},{"omission_demonstrated",false}}).dump()<<'\n';
        return 1;
    }
}
