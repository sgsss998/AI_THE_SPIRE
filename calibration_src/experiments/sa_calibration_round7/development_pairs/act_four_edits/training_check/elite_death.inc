if (bc.encounter==MonsterEncounter::SHIELD_AND_SPEAR && bc.monsters.monsterCount==2 && bc.monsters.monstersAlive==1 &&
    (id==MonsterId::SPIRE_SHIELD || id==MonsterId::SPIRE_SPEAR) &&
    bc.monsters.arr[1-idx].isTargetable() && bc.player.hasStatus<PlayerStatus::SURROUNDED>()) {
    bc.player.removeStatus<PlayerStatus::SURROUNDED>();
    bc.player.lastTargetedMonster=1-idx;
}
