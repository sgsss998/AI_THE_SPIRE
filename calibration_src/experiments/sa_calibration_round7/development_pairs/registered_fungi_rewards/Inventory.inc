            player.relics.clear();
            for(JsonElement el:config.getAsJsonArray("held")){
                JsonArray r=el.getAsJsonArray();String name=r.get(0).getAsString();
                AbstractRelic item=com.megacrit.cardcrawl.helpers.RelicLibrary.getRelic(name).makeCopy();
                if(!item.relicId.equals(name))throw new IllegalStateException("Missing original relic "+name);
                item.instantObtain(player,player.relics.size(),false);item.counter=r.get(1).getAsInt();
            }
            int slots=config.getAsJsonArray("belt").size();player.potions.clear();player.potionSlots=slots;
            for(int i=0;i<slots;i++)player.potions.add(new PotionSlot(i));
            JsonArray flags=config.getAsJsonArray("keys");Settings.hasRubyKey=flags.get(0).getAsBoolean();
            Settings.hasEmeraldKey=flags.get(1).getAsBoolean();Settings.hasSapphireKey=flags.get(2).getAsBoolean();
