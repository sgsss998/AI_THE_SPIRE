if (fatalSlot>=0 && outcome==Outcome::PLAYER_LOSS && player.curHp<=0 && initiatingTurn==turn && monsters.arr[fatalSlot].curHp>0) {
    monsters.arr[fatalSlot].moveHistory[0]=visibleMove;
    monsters.arr[fatalSlot].moveHistory[1]=earlierMove;
}
