// Isolated engine fixture: choose a starting deck/encounter, then legal Env
// actions only. Never sets monster HP, death flags, powers, queues or RNG state.
#include <iostream>
#include <stdexcept>
#include <vector>
#include <nlohmann/json.hpp>
#include "env/Env.h"
using namespace sts;
using namespace sts::env;
using nlohmann::json;

static void require(bool ok,const char *why) {if(!ok) throw std::runtime_error(why);}
static int handSlot(const Env &e,CardId id) {
    for(int i=0;i<e.bc.cards.cardsInHand;++i) if(e.bc.cards.hand[i].id==id) return i;
    throw std::runtime_error("fixture card absent");
}
static json state(const Env &e,int row) {
    const auto &m=e.bc.monsters.arr[row];
    std::vector<float> observation(OBS_SIZE); e.observe(observation.data());
    return {{"hp",m.curHp},{"half_dead",m.halfDead},{"gone",m.isDeadOrEscaped()},
            {"targetable",m.isTargetable()},{"weak",m.getStatus<MS::WEAK>()},
            {"observed_weak",observation[OBS_MONSTERS+MONSTER_W*row+MONSTER_BASE+static_cast<int>(MS::WEAK)]},
            {"input_state",static_cast<int>(e.bc.inputState)},{"turn",e.bc.turn}};
}
static void play(Env &e,CardId id,int row,json &actions) {
    int a=ACT_PLAY+5*handSlot(e,id)+row;
    require(e.isValid(a),"fixture card action illegal");
    require(e.step(a),"fixture card action refused"); actions.push_back(a);
}

int main() {
    try {
        for(std::uint64_t seed=1;seed<=16;++seed) {
            Env e; e.record=false; e.reset(seed,20,true,CharacterClass::SILENT);
            e.gc.deck=Deck();
            for(auto id:{CardId::NEUTRALIZE,CardId::STRIKE_GREEN,CardId::STRIKE_GREEN})
                e.gc.deck.obtainRaw(Card(id));
            e.gc.floorNum=1; e.gc.curRoom=Room::MONSTER; e.gc.screenState=ScreenState::BATTLE;
            e.bc=BattleContext(); e.bc.init(e.gc,MonsterEncounter::SMALL_SLIMES); e.inBattle=true;
            int row=-1;
            for(int i=0;i<e.bc.monsters.monsterCount;++i)
                if(e.bc.monsters.arr[i].id==MonsterId::ACID_SLIME_S) row=i;
            if(row<0) continue;
            json actions=json::array();
            play(e,CardId::NEUTRALIZE,row,actions);
            const auto alive=state(e,row);
            play(e,CardId::STRIKE_GREEN,row,actions);
            play(e,CardId::STRIKE_GREEN,row,actions);
            require(e.inBattle,"fixture battle ended; need another live monster");
            const auto dead=state(e,row);
            require(e.bc.monsters.arr[row].curHp==0 && !e.bc.monsters.arr[row].halfDead,"not ordinary death");
            require(e.bc.monsters.arr[row].getStatus<MS::WEAK>()==1,"weak residue not reproduced");
            require(e.isValid(ACT_END_TURN),"end turn unavailable");
            require(e.step(ACT_END_TURN),"end turn refused"); actions.push_back(ACT_END_TURN);
            const auto next=state(e,row);
            require(next.at("weak")==1 && next.at("observed_weak")==1,"weak residue did not persist");
            const int attack=ACT_PLAY+5*handSlot(e,CardId::STRIKE_GREEN)+row;
            require(!e.isValid(attack),"dead target unexpectedly legal");
            std::cout<<json({{"schema","dead-monster-power-probe-v1"},{"seed",seed},
                {"fixture","controlled three-card deck plus SMALL_SLIMES; not a natural run"},
                {"row",row},{"actions",actions},{"alive_after_neutralize",alive},
                {"after_lethal_strike",dead},{"next_player_turn",next},{"dead_target_legal",false},
                {"native_game_execution",false},{"normalization_applied",false},
                {"training_eligible",false}}).dump(2)<<'\n'; return 0;
        }
        throw std::runtime_error("no AcidSlime_S fixture within bounded seeds");
    } catch(const std::exception &e) {std::cout<<json({{"error",e.what()}}).dump()<<'\n';return 1;}
}
