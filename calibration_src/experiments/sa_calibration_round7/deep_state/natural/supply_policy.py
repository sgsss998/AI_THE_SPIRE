"""Buy and keep cards for an A20 run. The priorities depend only on public observations."""
from ...episode import CARD,option_row
from silent_env.observation import schema
RELIC={n+1:k for k,n in schema()['enums']['RelicId'].items()}
POTION={n+1:k for k,n in schema()['enums']['Potion'].items()}
CARDS=(
  'WRAITH_FORM CORPSE_EXPLOSION AFTER_IMAGE NOXIOUS_FUMES FOOTWORK GLASS_KNIFE BLADE_DANCE '
  'LEG_SWEEP MALAISE ADRENALINE BOUNCING_FLASK CRIPPLING_CLOUD PIERCING_WAIL DASH '
  'DAGGER_SPRAY BACKFLIP CALCULATED_GAMBLE PREDATOR WELL_LAID_PLANS DEADLY_POISON '
  'CLOAK_AND_DAGGER ACROBATICS POISONED_STAB DAGGER_THROW SNEAKY_STRIKE TERROR FLYING_KNEE').split()
ATTACK=('GLASS_KNIFE BLADE_DANCE DAGGER_SPRAY DASH BACKSTAB PREDATOR DAGGER_THROW '
        'RIDDLE_WITH_HOLES FLYING_KNEE SKEWER SNEAKY_STRIKE').split()
RELICS=('FOSSILIZED_HELIX','MUMMIFIED_HAND','KUNAI','SHURIKEN','PAPER_KRANE','PEN_NIB','ORICHALCUM','BRONZE_SCALES')
POTIONS=('GHOST_IN_A_JAR','FAIRY_POTION','FIRE_POTION','EXPLOSIVE_POTION','BLOCK_POTION','CUNNING_POTION')


def choose(frame,legal,flavor,visited_shops):
    v=frame.state.vector;floor=int(v[3]);page=frame.page
    if page=='SHOP_ROOM':
        if floor not in visited_shops and 110 in legal and v[2]>=50:
            visited_shops.add(floor);return 110
        if 171 in legal:return 171
    cards=CARDS
    if floor<16 or flavor%2:cards=ATTACK+CARDS
    if page=='SHOP_SCREEN':
        choices=[]
        for a in legal:
            row=option_row(v,a)
            if not row:continue
            kind,ident=row[:2]
            if kind==1 and CARD.get(ident) in cards:score=80-cards.index(CARD[ident])
            elif kind==2 and RELIC.get(ident) in RELICS:score=91-RELICS.index(RELIC[ident])
            elif kind==3 and POTION.get(ident) in POTIONS and any(x==0 for x in v[17:17+int(v[16])]):score=61-POTIONS.index(POTION[ident])
            else:continue
            choices.append((score,-row[3],a))
        if choices:return max(choices)[2]
        if 178 in legal:return 178
    if v[6]==2:
        for kind in (4,2,15,3):
            for a in legal:
                row=option_row(v,a)
                if row and row[0]==kind:
                    if kind==3 and not any(x==0 for x in v[17:17+int(v[16])]):continue
                    return a
    if v[6]==10:
        ranked=[(cards.index(CARD[r[1]]),a) for a in legal if (r:=option_row(v,a)) and r[0]==1 and CARD.get(r[1]) in cards]
        if ranked:return min(ranked)[1]
        if v[22]>=16:
            for a in (171,176,177):
                if a in legal:return a
    return None
