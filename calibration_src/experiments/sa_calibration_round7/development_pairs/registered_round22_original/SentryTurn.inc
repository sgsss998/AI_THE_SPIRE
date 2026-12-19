        JsonArray party=new JsonArray();
        for(AbstractMonster actor: AbstractDungeon.getCurrRoom().monsters.monsters){
            JsonObject member=new JsonObject();
            member.addProperty("object",System.identityHashCode(actor));
            member.addProperty("id",actor.id);
            member.addProperty("hp",actor.currentHealth);
            member.addProperty("maximum",actor.maxHealth);
            member.addProperty("gone",actor.isDeadOrEscaped());
            member.addProperty("intent",actor.intent.name());
            member.addProperty("move",actor.nextMove);
            member.addProperty("shown_damage",actor.getIntentDmg());
            member.addProperty("moves",actor.moveHistory.toString());
            member.add("powers",powers(actor));
            party.add(member);
        }
        q.add("sentries",party);
