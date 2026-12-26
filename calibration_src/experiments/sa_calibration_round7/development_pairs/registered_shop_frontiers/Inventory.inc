            if(p.hasRelic("MawBank")){
                AbstractRelic bank=p.getRelic("MawBank");bank.usedUp=src.get("bank").getAsInt()==0;
                if(bank.usedUp)bank.counter=-2;
            }
            p.potions.clear();JsonArray belt=cfg.getAsJsonArray("belt");p.potionSlots=belt.size();
            for(int i=0;i<belt.size();i++){
                p.potions.add(new com.megacrit.cardcrawl.potions.PotionSlot(i));
                if(!belt.get(i).isJsonNull())p.obtainPotion(i,com.megacrit.cardcrawl.helpers.PotionHelper.getPotion(belt.get(i).getAsString()));
            }
            Settings.hasRubyKey=stats.get(12).getAsInt()!=0;Settings.hasEmeraldKey=stats.get(13).getAsInt()!=0;
            Settings.hasSapphireKey=stats.get(14).getAsInt()!=0;
