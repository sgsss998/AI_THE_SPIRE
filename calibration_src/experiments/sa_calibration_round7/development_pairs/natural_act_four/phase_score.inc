// Reward resources that survive the Awakened One's cleanse. A fresh poison stack
// and a retained Catalyst in phase two can be worth more than a phase-one burst.
static double quality(const BattleContext& b,int v,uint64_t hash) {
    const auto& p=b.player;const auto& boss=b.monsters.arr[2];
    const bool phase2=boss.miscInfo!=0;
    int dmg=0,hits=0,ghost=p.getStatus<PlayerStatus::INTANGIBLE>();
    double cult_debt=0,splash=0;
    for(int i=0;i<3;i++) {
        const auto& m=b.monsters.arr[i];if(!m.isTargetable())continue;
        auto hit=m.getMoveBaseDamage(b);
        if(hit.damage>0){dmg+=hit.attackCount*m.calculateDamageToPlayer(b,hit.damage);hits+=hit.attackCount;}
        if(i==2)continue;
        double leak=std::max(0.,m.curHp-std::max(0,2*m.poison-1)*.8);
        cult_debt+=leak+11.+m.strength*2.3;
        if(m.getStatus<MonsterStatus::CORPSE_EXPLOSION>()>0)
            splash+=m.maxHp*(1.-.5*leak/std::max(1,m.maxHp))*pref(v,9,.6,1.75);
    }
    int cat=0,burst=0,wraith=0,source=0,chand=0,trash=0;
    auto count=[&](const CardInstance& c,bool held) {
        if(c.id==CardId::CATALYST){cat+=c.upgraded?2:1;chand+=held;}
        burst+=c.id==CardId::BURST;
        wraith+=c.id==CardId::WRAITH_FORM?(c.upgraded?3:2):0;
        source+=c.id==CardId::BOUNCING_FLASK||c.id==CardId::DEADLY_POISON||c.id==CardId::CRIPPLING_CLOUD||c.id==CardId::CORPSE_EXPLOSION;
        if(held)trash+=c.id==CardId::ASCENDERS_BANE||c.id==CardId::GRAND_FINALE||c.id==CardId::WELL_LAID_PLANS;
    };
    for(int j=0;j<b.cards.cardsInHand;j++)count(b.cards.hand[j],true);
    for(const auto& c:b.cards.drawPile)count(c,false);
    for(const auto& c:b.cards.discardPile)count(c,false);
    const double turns=pref(v,0,2.1,6.9),tick=std::max(0.,boss.poison*turns-.5*turns*(turns-1));
    double next=std::max(0,(ghost?hits:dmg)-p.block);
    double health=p.curHp-std::min<double>(p.curHp,next)*.86;
    double engine=p.getStatus<PlayerStatus::NOXIOUS_FUMES>()*pref(v,1,3.5,14.)+p.getStatus<PlayerStatus::AFTER_IMAGE>()*3.;
    double value=health*pref(v,2,1.,2.8)+ghost*pref(v,3,11.,29.)
        -(boss.curHp+(phase2?0:320)-std::min<double>(boss.curHp,tick))*pref(v,4,.5,1.25)
        -cult_debt*pref(v,5,.65,1.65)+splash+engine-boss.strength*pref(v,6,1.,5.);
    if(!phase2) value+=std::min(3,cat)*pref(v,7,6.,41.)+wraith*pref(v,8,3.,13.)+std::min(burst,1)*7.;
    else value+=std::min(1,chand)*std::min(22,boss.poison)*pref(v,13,.2,1.7);
    value-=std::max(0,b.cards.cardsInHand-7)*pref(v,10,1.,8.)+trash*1.8;
    return value+pref(v,12,.1,4.)*(scramble(hash^scramble(v+1))>>11)/9007199254740992.;
}
