// Remember the actual announced last-elite attack for the duration of this end turn.
int fatalSlot=-1;
auto visibleMove=MonsterMoveId::INVALID, earlierMove=MonsterMoveId::INVALID;
int initiatingTurn=turn;
if (endTurnQueued && encounter==MonsterEncounter::SHIELD_AND_SPEAR && monsters.monsterCount==2 && monsters.monstersAlive==1) {
    int i=monsters.arr[0].isTargetable()?0:1;
    auto& actor=monsters.arr[i];
    if (actor.isTargetable()) {
        auto hit=actor.getMoveBaseDamage(*this);
        if (hit.damage>0 && actor.calculateDamageToPlayer(*this,hit.damage)*hit.attackCount>=player.curHp+player.block) {
            fatalSlot=i;visibleMove=actor.moveHistory[0];earlierMove=actor.moveHistory[1];
        }
    }
}
