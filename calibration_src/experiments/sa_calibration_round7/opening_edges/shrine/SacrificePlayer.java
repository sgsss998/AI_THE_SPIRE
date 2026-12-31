package com.megacrit.cardcrawl.characters;

/** Records the argument requested by the original event; allocated without a graphics context. */
public class SacrificePlayer extends TheSilent {
    public int healing,added;
    SacrificePlayer(){super("test");}
    public void heal(int amount){healing+=amount;currentHealth=Math.min(maxHealth,currentHealth+amount);}
    public void increaseMaxHp(int amount,boolean show){added+=amount;maxHealth+=amount;currentHealth+=amount;}
}
