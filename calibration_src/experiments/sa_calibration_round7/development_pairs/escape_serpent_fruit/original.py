"""Run controlled branches of development seed 4000025 in the installed original game."""
import json, sys
from pathlib import Path
from ..event_deck_selection import live
from ... import campaign

HERE=Path(__file__).resolve().parent
SEED=4000025
DECK=['AscendersBane']+['Strike_G']*5+['Defend_G']*5+['Survivor','Neutralize','Masterful Stab']


def specification(scene,op):
    drink=op=='use';hp=[35,66];wallet=47;num=0;belt=True;script=[]
    def take(screen,cmd):
        script.append([screen,cmd,hp[:],wallet,num,belt])
    def potion(screen):
        nonlocal hp,belt
        take(screen,'potion '+op+' 1');belt=False
        if drink:hp=[40,71]
    if scene=='smoke':
        take('NONE','potion use 0');potion('COMBAT_REWARD');take('COMBAT_REWARD','proceed')
    elif scene=='decline':
        take('EVENT','choose 1');potion('EVENT');take('EVENT','choose 0')
    else:
        take('EVENT','choose 0')
        if scene=='continue':potion('EVENT')
        take('EVENT','choose 0');wallet=197;num=1
        if scene=='leave':potion('EVENT')
        take('EVENT','choose 0')
    take('MAP','stop')
    return script


def run(scene,op,encounter):
    plan=dict(seed=SEED,scene=scene,encounter=encounter,script=specification(scene,op),deck=[[c,0] for c in DECK])
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(plan,display=display)))
        return ['-Dspire.r7.escapejuice='+str(root/'plan')]
    label=f'fruit-{scene}-{op}'
    result=live.run(SEED,label,[HERE/'FixtureRoom.java'],HERE/'peer.py',prepare)
    rows=result['rows'];start=rows[0];end=rows[-1]
    assert [r.get('sent') for r in rows]==[r[1] for r in plan['script'][:-1]]+[None]
    for row,expected in zip(rows,plan['script']):
        screen,command,hp,gold,curses,fruit=expected
        assert [row['screen'],row['hp'],row['gold']]==[screen,hp,gold]
        assert row['deck'][:len(DECK)]==start['deck'] and len(row['deck'])==len(DECK)+curses
        assert [c[1] for c in row['deck'][len(DECK):]]==['Doubt']*curses
        assert row['relics']==start['relics']
        if command.startswith('potion ') and command.endswith('1'):
            assert row['belt'][1]==['Fruit Juice',True,True]
        if screen=='COMBAT_REWARD':assert row['rewards']==[]
    assert [c[1:] for c in start['deck']]==plan['deck']
    assert end['belt']==[['Potion Slot',False,False]]*2
    result.update(plan=plan,kind='controlled_retail_room',peer_sha256=campaign.sha(HERE/'peer.py'))
    campaign.write(HERE/('ORIGINAL_'+scene+'_'+op+'.json'),result)
    print(scene,op,[(r['screen'],r['gold'],r['hp'],sum(c[1]=='Doubt' for c in r['deck'])) for r in rows],flush=True)

if __name__=='__main__':
    for spec in sys.argv[1:]:
        fields=spec.split('/');run(fields[0],fields[1],fields[2] if len(fields)>2 else '')
