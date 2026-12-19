        com.megacrit.cardcrawl.rooms.TreasureRoomBoss room=new com.megacrit.cardcrawl.rooms.TreasureRoomBoss();
        AbstractDungeon.getCurrMapNode().room=room;room.onPlayerEntry();
        com.megacrit.cardcrawl.rewards.chests.BossChest chest=(com.megacrit.cardcrawl.rewards.chests.BossChest)room.chest;
        chest.relics.clear();
        for(JsonElement e:cfg.getAsJsonArray("chest"))
            chest.relics.add((AbstractRelic)Class.forName("com.megacrit.cardcrawl.relics."+e.getAsString()).newInstance());
        chest.isOpen=true;chest.open(false);
        AbstractDungeon.miscRng.random.setState(Long.parseUnsignedLong(rng.get(0).getAsString()),Long.parseUnsignedLong(rng.get(1).getAsString()));
        AbstractDungeon.miscRng.counter=rng.get(2).getAsInt();
    }
}
