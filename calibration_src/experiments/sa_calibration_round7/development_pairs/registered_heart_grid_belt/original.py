"""Independently exercise physical duplicates, cancellation and potion discard in the original campfire."""
import json,sys
from . import source
from ..campfire_inventory import original as rest
from ..event_deck_selection import live

PLANS={
    'keep_second_catalyst':['smith','slot13','undo','slot17','confirm'],
    'discard_then_back':['smith','potion discard 0','back','smith','slot15','confirm'],
    'discard_in_preview':['smith','slot15','potion discard 0','undo','slot8','confirm']}
def run(name):
    s=source.read();g=s['snapshot']['328']['game_state'];c=s['snapshot']['329']['game_state']
    cfg=dict(seed=str(s['seed']),stats=[g[k] for k in ('current_hp','max_hp','gold','floor','act')],
             keys=[1,1,1],held=[['PandorasBox',0],['QuestionCard',0],['BlueCandle',0],['RunicPyramid',0]],
             deck=[[d['id'],d['upgrades']] for d in g['deck']],belt=['PowerPotion',None],script=PLANS[name])
    def prepare(path,display):
        (path/'plan').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.rest='+str(path/'plan')]
    src=rest.HERE/'RestPosition.java';peer=rest.HERE/'peer.py'
    real=live.run(s['seed'],'floor-25-'+name,[src],peer,prepare)
    rows=real['rows'];assert [r['target'] for r in rows[:-1]]==cfg['script']
    assert [(r[0],r[1]) for r in rows[0]['relics']]==[(r['id'],r['counter']) for r in g['relics']]
    assert rows[0]['deck'] and [c[1:] for c in rows[0]['deck']]==cfg['deck']
    for r in rows:
        if r['screen']=='GRID':
            assert r['shown']==s['physical'] and all(not b[1] for b in r['belt'])
            assert r['belt'][0] in (['PowerPotion',False,True],['Potion Slot',False,False])
    delta=[j for j,(a,b) in enumerate(zip(rows[0]['deck'],rows[-1]['deck'])) if a!=b]
    last_slot=[r['chosen_position'] for r in rows if 'chosen_position' in r][-1]
    assert delta==[last_slot] and (rows[-1]['deck'][last_slot][0:2]==rows[0]['deck'][last_slot][0:2] and rows[-1]['deck'][last_slot][2]==1)
    source.campaign.write(source.HERE/f'RETAIL_{name}.json',dict(source=real['source'],branch=name,fixture_sources=real['fixture_sources'],
        peer=source.campaign.sha(peer),inputs=cfg,rows=rows,physical_upgraded_position=last_slot))
    print(name,len(rows),last_slot,rows[-1]['belt'],flush=True)
if __name__=='__main__':
    for k in sys.argv[1:] or PLANS:run(k)
