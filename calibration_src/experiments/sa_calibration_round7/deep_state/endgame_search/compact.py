"""Build a smaller poison or defence deck and prefer energy at boss-relic choices."""
from ..natural.opening_portfolio import CARD,RELIC,physical_swap
from ..natural.city_survival import choices
from ..natural.run import follow,replay
from ...episode import option_row
from ..collector import with_torches as DEFAULT
from importlib import import_module

POISON=('WRAITH_FORM','CATALYST','NOXIOUS_FUMES','BOUNCING_FLASK','CORPSE_EXPLOSION','AFTER_IMAGE','FOOTWORK','ADRENALINE','BURST','PIERCING_WAIL','LEG_SWEEP','BACKFLIP','WELL_LAID_PLANS','MALAISE','CRIPPLING_CLOUD','DEADLY_POISON','BLADE_DANCE')
EARLY=('GLASS_KNIFE','DASH','PREDATOR','BLADE_DANCE','DAGGER_SPRAY','BACKSTAB','CLOAK_AND_DAGGER','DAGGER_THROW')
ENERGY=('FUSION_HAMMER','CURSED_KEY','SOZU','PHILOSOPHERS_STONE','RUNIC_PYRAMID','COFFEE_DRIPPER','BUSTED_CROWN','ECTOPLASM','SLAVERS_COLLAR','VELVET_CHOKER','SNECKO_EYE','HOVERING_KITE','WRIST_BLADE')
def build(style):
    rooms=choices(2)
    def pick(f,legal):
        v=f.state.vector
        a=physical_swap(f,legal) if style=='swap_poison' else None
        if a is not None:return a
        physical=[(a,option_row(v,a)) for a in legal if 110<=a<166]
        if f.page=='BOSS_RELIC_PICKER':
            offers=[(ENERGY.index(RELIC[r[1]]),a) for a,r in physical if r and r[0]==2 and RELIC[r[1]] in ENERGY]
            if offers:return min(offers)[1]
        if v[6]==10:
            names=[CARD.get(int(x)) for x in v[706:898:2] if x]
            ranked=tuple(EARLY)+POISON if v[3]<7 else POISON
            def score(card):
                if card not in ranked:return -100
                count=names.count(card)
                if count>=2 or count>=1 and card not in ('WRAITH_FORM','ADRENALINE','CATALYST','BLADE_DANCE','FOOTWORK','LEG_SWEEP','PIERCING_WAIL'):return -100
                return 40-ranked.index(card)-count*8
            offers=[(score(CARD[r[1]]),a) for a,r in physical if r and r[0]==1]
            if offers and max(offers)[0]>=(24 if len(names)>=21 else 15):return max(offers)[1]
            for a in (177,171,176):
                if a in legal:return a
        return rooms(f,legal)
    return pick

def game(seed,style='swap_poison',edition=DEFAULT,width=110,verify=True):
    ed=import_module(edition) if isinstance(edition,str) else edition
    q=follow(seed,-width,0,edition=ed,explicit_actions=[],opening_record={},flavor=62,defensive=True,commit_choices=True,
             boss_style=6,planned_rooms=build(style))
    q['policy']=style;q['source']='Silent A20 from Neow; does not read an old game or seed list.'
    if verify:q['independent_replay']=replay(q)
    return q
