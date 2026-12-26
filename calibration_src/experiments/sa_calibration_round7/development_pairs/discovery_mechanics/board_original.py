from pathlib import Path
import json
from . import live,survey,matching
from ...deep_events.v70_encounters import sample
JAVA={'SHURIKEN':'Shuriken','RING_OF_THE_SNAKE':'SnakeRing','RUNIC_PYRAMID':'RunicPyramid','HOVERING_KITE':'HoveringKite',
      'SLAVERS_COLLAR':'SlaversCollar','SACRED_BARK':'SacredBark','BAG_OF_MARBLES':'BagOfMarbles','ORNAMENTAL_FAN':'OrnamentalFan',
      'COFFEE_DRIPPER':'CoffeeDripper','PRESERVED_INSECT':'PreservedInsect'}
def run(i):
    cfg=survey.campaign.read(survey.HERE/f'MATCH_START_{i}.json')
    def prepare(root,display):
        state=[cfg['seed'],cfg['floor'],*map(int,cfg['hp']),*cfg['card_rng']]
        held=[JAVA[k] for k,_ in cfg['relics']]
        potions={'EXPLOSIVE_POTION':'ExplosivePotion','WEAK_POTION':'WeakenPotion','LIQUID_MEMORIES':'LiquidMemories','SKILL_POTION':'SkillPotion','GAMBLERS_BREW':'GamblersBrew',None:'-'}
        lines=['~'.join(map(str,state)),'~'.join(held),'~'.join(potions[k] for k in cfg['belt']),*(str(name)+'~'+str(up) for name,up in cfg['deck'])]
        (root/'config').write_text('\n'.join(lines))
        (root/'plan').write_text(json.dumps(dict(display=display,floor=cfg['floor'],drop=next((i for i,k in enumerate(cfg['belt']) if k),None))))
        return ['-Dspire.r7.encounter='+str(root/'config')]
    orig=live.run(cfg['seed'],'match-'+str(i),[survey.HERE/'FixtureMatch.java',sample.HERE/'MatchObserver.java'],survey.HERE/'board_peer.py',prepare)
    rows=[r for r in orig['rows'] if not r.get('sent','').startswith('potion')];layout=rows[2]['board']['actual']
    orig['comparison']=dict(layout=cfg['layout']==layout,initial_deck=cfg['deck']==rows[0]['deck'],
        resources=all(r['hp']==cfg['hp'] for r in rows),stable_relics=all(r['relics']==rows[0]['relics'] for r in rows),
        pickup=rows[-1]['deck']==rows[0]['deck']+[[layout[rows[2]['clicked']],0]],
        remaining_tiles=len(rows[-1]['options']),attempts=rows[-1]['board']['attempts'])
    survey.campaign.write(survey.HERE/f'RETAIL_MATCH_{i}.json',orig)
    assert all(orig['comparison'][k] for k in ('layout','initial_deck','resources','stable_relics','pickup')) and orig['comparison']['remaining_tiles']==10, (i,orig['comparison'],layout,cfg['layout'])
    print(i,cfg['floor'],orig['comparison'],flush=True)
if __name__=='__main__':
    import sys
    for value in sys.argv[1:]:run(int(value))
