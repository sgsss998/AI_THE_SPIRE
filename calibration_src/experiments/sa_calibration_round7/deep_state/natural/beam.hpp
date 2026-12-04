#include <algorithm>
#include <memory>
#include <unordered_set>
#include <vector>
// Keep a limited number of distinct tactical continuations. Hash collisions only prune search alternatives.
struct Branch {
    std::unique_ptr<sts::BattleContext> bc;
    std::vector<sts::search::Action> line;
    double score=0;
    std::uint64_t hash=0;
};
static std::uint64_t position(const sts::BattleContext& b){
    std::uint64_t h=0xcbf29ce484222325ULL;
    auto add=[&h](std::uint64_t v){h=(h^v)*0x100000001b3ULL;};
    auto card=[&](const sts::CardInstance& c){add(static_cast<int>(c.id));add(c.costForTurn);add(c.upgraded);
        add(c.freeToPlayOnce);add(c.specialData);};
    add(b.turn);add(static_cast<int>(b.inputState));add(static_cast<int>(b.cardSelectInfo.cardSelectTask));add(b.player.curHp);
    add(b.player.energy);add(b.player.block);add(b.player.strength);add(b.player.dexterity);add(b.player.statusBits0);
    add(b.player.statusBits1);add(b.player.inkBottleCounter);add(b.player.penNibCounter);add(b.player.nunchakuCounter);
    for(auto &kv:b.player.statusMap){add(static_cast<int>(kv.first));add(kv.second);}
    for(auto pot:b.potions)add(static_cast<int>(pot));
    for(int j=0;j<b.monsters.monsterCount;j++){auto&m=b.monsters.arr[j];add(static_cast<int>(m.id));add(m.curHp);add(m.block);
        add(m.statusBits);add(m.poison);add(m.strength);add(m.vulnerable);add(m.weak);add(m.uniquePower0);add(m.uniquePower1);
        add(static_cast<int>(m.moveHistory[0]));}
    for(int i=0;i<b.cards.cardsInHand;i++)card(b.cards.hand[i]);add(111111);
    for(auto &c:b.cards.drawPile)card(c);add(222222);
    for(auto &c:b.cards.discardPile)card(c);
    return h;
}
static double value(const sts::BattleContext &b,bool defensive=false,int bossStyle=0){
    int attack=0;double burden=0;
    for(int j=0;j<b.monsters.monsterCount;j++){
        const auto&m=b.monsters.arr[j];if(m.curHp<=0||!m.isTargetable())continue;
        auto dmg=m.getMoveBaseDamage(b);
        if(dmg.damage>0)attack+=m.calculateDamageToPlayer(b,dmg.damage)*dmg.attackCount;
        double hp=std::max(0.0,m.curHp-2.8*m.poison);
        if(m.id==sts::MonsterId::SLIME_BOSS)hp+=2*std::min(hp,m.maxHp/2.0);
        if(m.id==sts::MonsterId::ACID_SLIME_L||m.id==sts::MonsterId::SPIKE_SLIME_L)hp+=std::min(hp,m.maxHp/2.0);
        burden+=hp+std::min(10,m.block)*.25+4+1.2*m.strength-.6*m.weak;
    }
    if(bossStyle && b.monsters.monsterCount==3 && b.monsters.arr[1].id==sts::MonsterId::BRONZE_AUTOMATON){
        const auto &boss=b.monsters.arr[1];
        double orbs=0;
        for(int slot:{0,2}){
            const auto &orb=b.monsters.arr[slot];
            if(orb.id!=sts::MonsterId::BRONZE_ORB||!orb.isTargetable())continue;
            orbs+=std::max(0.0,orb.curHp-4.0*orb.poison)+(bossStyle%3==1?24:4);
        }
        const int incoming=std::max(0,attack-b.player.block);
        double hp=std::max(0.0,boss.curHp-(bossStyle%2?4.0:7.0)*boss.poison);
        const double powers=8.0*b.player.getStatus<PlayerStatus::NOXIOUS_FUMES>()
                +6.0*b.player.getStatus<PlayerStatus::THOUSAND_CUTS>()+6.0*b.player.dexterity;
        const double orbWeight=bossStyle%3==1?1.4:bossStyle%3==2?.35:0.;
        const double healthWeight=1.3+.65*((bossStyle-1)/3);
        return healthWeight*b.player.curHp-.9*std::min(incoming,b.player.curHp)-(.65*hp+orbWeight*orbs)
               +powers+2.*b.player.strength+7.*b.player.getStatus<PlayerStatus::INTANGIBLE>()
               +.25*b.player.energy+.12*b.player.block;
    }
    if(defensive){
        int intangible=b.player.getStatus<PlayerStatus::INTANGIBLE>();
        int enemies=b.monsters.getTargetableCount();
        int powers=b.player.getStatus<PlayerStatus::THOUSAND_CUTS>()*(1+enemies)
                +b.player.getStatus<PlayerStatus::AFTER_IMAGE>()*3
                +b.player.getStatus<PlayerStatus::NOXIOUS_FUMES>()*(2+enemies);
        int expected=std::max(0,attack-b.player.block);
        return b.player.curHp*2.1-std::min(b.player.curHp,expected)*.8-burden*.55
               +std::min(2,intangible)*12+2.4*powers+2*b.player.strength+3*b.player.dexterity
               +.3*b.player.energy+2.5*b.potionCount;
    }
    return b.player.curHp*1.4 + std::min(b.player.block,attack)*.85 - burden*.42
          + 1.4*b.player.strength+3*b.player.dexterity+3*b.potionCount
          + 2*b.player.getStatus<PlayerStatus::NOXIOUS_FUMES>() + .2*b.player.energy;
}
static void trim(std::vector<Branch>& group,int width){
    if(group.empty())return;
    std::stable_sort(group.begin(),group.end(),[](const auto&x,const auto&y){return x.score>y.score;});
    std::unordered_set<std::uint64_t> seen;
    auto dst=group.begin();
    for(auto cur=group.begin();cur!=group.end()&&dst-group.begin()<width;cur++){
        if(!seen.insert(cur->hash).second)continue;
        if(dst!=cur)*dst=std::move(*cur);dst++;
    }
    group.erase(dst,group.end());
}
static std::vector<sts::search::Action> beam(const sts::BattleContext& initial,int width,bool defensive=false,int bossStyle=0){
    using namespace sts;
    search::BattleScumSearcher2 enumerator(initial);
    std::vector<Branch> roots;roots.push_back({std::make_unique<BattleContext>(initial),{},0,0});
    std::vector<search::Action> best,bestLoss;int bestHP=-1;double lossScore=-1e30;int firstWin=-1;
    for(int turn=0;turn<30&&!roots.empty();turn++){
        std::vector<Branch> next;
        for(int depth=0;depth<20&&!roots.empty();depth++){
            std::vector<Branch> work;
            for(auto& root:roots){
                search::BattleScumSearcher2::Node options;
                const auto task=root.bc->cardSelectInfo.cardSelectTask;
                if(root.bc->inputState==InputState::CARD_SELECT &&
                   (task==CardSelectTask::SECRET_WEAPON||task==CardSelectTask::SECRET_TECHNIQUE)){
                    // These screens select a filtered grid position, which can differ from its draw-pile index.
                    for(const auto &choice:search::Action::enumerateCardSelectActions(*root.bc))
                        if(choice.isValidAction(*root.bc))options.edges.push_back({choice});
                } else enumerator.enumerateActionsForNode(options,*root.bc);
                for(auto&edge:options.edges){
                    auto b=std::make_unique<BattleContext>(*root.bc);edge.action.execute(*b);
                    auto line=root.line;line.push_back(edge.action);
                    if(b->outcome!=Outcome::UNDECIDED){
                        if(b->outcome==Outcome::PLAYER_VICTORY&&b->player.curHp>bestHP){bestHP=b->player.curHp;best=line;if(firstWin<0)firstWin=turn;}
                        else if(bestHP<0){auto score=value(*b,defensive,bossStyle);if(score>lossScore){bestLoss=line;lossScore=score;}}
                        continue;
                    }
                    auto h=position(*b);auto score=value(*b,defensive,bossStyle);
                    auto &dst=b->turn>root.bc->turn?next:work;
                    dst.push_back({std::move(b),std::move(line),score,h});
                    if(dst.size()>=std::size_t(width*3))trim(dst,width);
                }
            }
            trim(work,width);roots=std::move(work);
        }
        if(bestHP>=0 && (!defensive || bestHP>=initial.player.curHp || turn>=firstWin+3))break;
        trim(next,width);roots=std::move(next);
    }
    return bestHP>=0?best:bestLoss;
}
