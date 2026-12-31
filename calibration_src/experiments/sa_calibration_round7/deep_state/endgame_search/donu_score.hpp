static double quality(const BattleContext& b, int variant, std::uint64_t hash) {
    const auto& p = b.player;
    double damage = 0, enemies = 0;
    int alive = 0;
    const double horizon = pref(variant,0,3,8);
    const bool fragile = p.getStatus<PlayerStatus::INTANGIBLE>() > 0;
    for (int i=0; i<b.monsters.monsterCount; ++i) {
        const auto& m = b.monsters.arr[i];
        if (!m.isTargetable()) continue;
        ++alive;
        auto hit = m.getMoveBaseDamage(b);
        if (hit.damage>0)
            damage += (fragile ? std::min(1,m.calculateDamageToPlayer(b,hit.damage)) :
                                 m.calculateDamageToPlayer(b,hit.damage))*hit.attackCount;
        const double poison = std::max(0.,m.poison*horizon - horizon*(horizon-1)*.5);
        const auto focus = variant%4==0 ? MonsterId::DECA : MonsterId::DONU;
        const double priority = m.id==focus ? pref(variant,1,1.6,3.5) : .65;
        enemies += priority*(std::max(0., m.curHp-poison)+.13*m.block);
        enemies += m.strength*1.2 - std::min(4,int(m.weak))*2.;
    }
    const double exposure = std::max(0.,damage-p.block);
    const double health = p.curHp*pref(variant,2,2.4,6.8)
                        - exposure*pref(variant,3,1.4,4.1);
    const double setup = p.getStatus<PlayerStatus::NOXIOUS_FUMES>()*14.
                       + p.dexterity*pref(variant,4,3.,12.)
                       + p.strength*4.+ p.getStatus<PlayerStatus::AFTER_IMAGE>()*12.
                       + p.getStatus<PlayerStatus::INTANGIBLE>()*pref(variant,5,9.,30.);
    const double noise = (scramble(hash^scramble(variant+15))>>11)/9007199254740992.;
    return health+setup-enemies-alive*pref(variant,6,45.,110.)+noise*9.;
}
