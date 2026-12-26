            Random rng=AbstractDungeon.potionRng;
            JsonArray words=new JsonArray();words.add(Long.toUnsignedString(rng.random.getState(0)));
            words.add(Long.toUnsignedString(rng.random.getState(1)));words.add(rng.counter);
            JsonObject packet=new JsonObject();packet.add("words",words);JsonArray beltIds=new JsonArray();
            for(com.megacrit.cardcrawl.potions.AbstractPotion p:AbstractDungeon.player.potions)beltIds.add(p.ID);
            packet.add("belt",beltIds);packet.addProperty("hp",AbstractDungeon.player.currentHealth);
            String r=packet.toString();
            Path receipt=config.resolveSibling("potion-state");
            if(!r.equals(lastPotion)){
                Path draft=config.resolveSibling("potion-state.tmp");Files.write(draft,r.getBytes("UTF-8"));
                Files.move(draft,receipt,StandardCopyOption.REPLACE_EXISTING);lastPotion=r;
            }
