        int roomId=cfg.get("room").getAsInt();
        AbstractRoom room;
        if(roomId==6){
            TreasureRoom t=new TreasureRoom();t.chest=new SmallChest();t.chest.isOpen=true;room=t;
        } else if(roomId==4){room=new MonsterRoomElite();}
        else if(roomId==5){room=new MonsterRoom();}
        else {throw new IllegalArgumentException("Untested reward room "+roomId);}
        AbstractDungeon.getCurrMapNode().room=room;
        room.phase=AbstractRoom.RoomPhase.COMPLETE;room.rewardTime=true;room.isBattleOver=true;
        AbstractDungeon.combatRewardScreen.open();
        java.util.ArrayList<RewardItem> list=AbstractDungeon.combatRewardScreen.rewards;
        list.clear();
        RewardItem linked=null;
        for(JsonElement entry:cfg.getAsJsonArray("offers")){
            JsonArray row=entry.getAsJsonArray();
            switch(row.get(0).getAsString()){
                case "RELIC":linked=new RewardItem(relic(row.get(1).getAsString()));list.add(linked);break;
                case "KEY":if(linked==null)throw new IllegalStateException("Missing linked relic");
                    list.add(new RewardItem(linked,RewardItem.RewardType.SAPPHIRE_KEY));break;
                case "GOLD":list.add(new RewardItem(row.get(1).getAsInt()));break;
                case "POTION":list.add(new RewardItem(PotionHelper.getPotion(row.get(1).getAsString())));break;
                default:throw new IllegalArgumentException("Unknown reward");
            }
        }
        java.util.Map<Integer,RewardItem> groups=new java.util.LinkedHashMap<>();
        for(JsonElement entry:cfg.getAsJsonArray("cards")){
            JsonArray card=entry.getAsJsonArray();int group=card.get(2).getAsInt();
            RewardItem item=groups.get(group);
            if(item==null){item=new RewardItem();item.cards.clear();groups.put(group,item);list.add(item);}
            item.cards.add(CardLibrary.getCopy(card.get(0).getAsString(),card.get(1).getAsInt(),0));
        }
        if(room.rewards!=list){room.rewards.clear();room.rewards.addAll(list);}
        AbstractDungeon.combatRewardScreen.positionRewards();
        AbstractDungeon.potionRng=random(cfg.getAsJsonArray("potion_stream"));
