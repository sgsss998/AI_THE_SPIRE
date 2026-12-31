"""Replay every witnessed native choice, including unmark, confirm, potion and final leave."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from . import source,candidate,session
from .source import campaign
from ..following_combat.capture import replay,step
from ..discovery_boundaries.smith import references
from ..matching_inventory.retail import norm
from ...shop_range.followup.effects import POOL
from .rules import expected
from silent_env.action193 import choice_action

def run(path):
    x=campaign.read(path);i=x['index'];case=campaign.read(source.CASES/f'CASE_{i}.json')
    e,s,f=replay(candidate,case['job'],case['prefix'][:-1]);initial=f;names=e._source._backend.CARD_IDS
    n=len(x['picked']);original_stats=f.state.vector[:3];initial_relics=tuple(f.state.vector[32:112]);rng=tuple(map(int,x['inputs']['rng']))
    pots={item['wire']:item['id'] for item in POOL};frames=[]
    for ni,r in enumerate(x['rows']):
        op=r.get('input');v=f.state.vector;cards=session.event.current_deck(e)
        assert not f.action_gaps,(i,ni,f.page,f.action_gaps)
        assert [[names[c-1],u] for c,u,_,_ in cards]==[c[1:] for c in r['deck']],(i,ni,f.page,'physical deck')
        if ni and r['screen']!='EVENT':
            assert tuple(203+j for j in r['shown'])==v[2684:2684+len(r['shown'])]
            if n==2:
                assert v[28]==len(r['selected']) and [r['shown'][k] for k in range(len(r['shown'])) if v[325+6*k]]==r['selected']
            else:assert int(bool(r['confirm']))==v[28] and r['confirm']==(f.page=='PERMANENT_CARD_PREVIEW')
        native_final=op is None
        current_rng=session.event.effects.reader().streams(e._source._env)[1]
        assert current_rng==(tuple(map(int,x['trace'][-1]['rng'])) if native_final else rng),(i,ni,'misc RNG')
        assert v[:3]==(r['hp'],r['max_hp'],r['gold']) and v[32:112]==initial_relics and r['relics']==x['rows'][0]['relics']
        assert [norm(pots.get(c,'Potion Slot')) for c in v[17:17+int(v[16])]]==[norm(p[0]) for p in r['belt']]
        menu={70+j for j,p in enumerate(r['belt']) if p[1]}|{105+j for j,p in enumerate(r['belt']) if p[2]}
        if r['screen']=='GRID' and r['confirm']:menu|={172,173}
        else:menu|={choice_action(j) for j in range(len(r['shown'] if r['screen']=='GRID' else r['options']))}
        native_refs=[]
        current_ids=[card[0] for card in r['deck']]
        for mark in x['inputs']['refs']:
            native_refs.append(current_ids.index(x['rows'][0]['deck'][mark-1][0])+1 if mark else 0)
        encoded_refs=tuple(map(int,references(f,e).state.vector[3115:3118]))
        assert encoded_refs==tuple(native_refs),(i,ni,'bottled identity',encoded_refs,native_refs)
        actual={j for j,t in enumerate(f.supported_actions) if t}
        assert actual==menu,(i,ni,f.page,sorted(actual^menu),f.action_gaps)
        assert not candidate.checks.audit_frame(f),(i,ni,'frame audit')
        frames.append(dict(public=f.page,native=r['screen'],selected=r['selected'],shown=r['shown'],legal=sorted(actual),rng=current_rng,bottles=encoded_refs,raw=e._raw.packet_sha256))
        if native_final:break
        cmd=r['sent'].split()
        a=choice_action(int(cmd[-1])) if cmd[0]=='choose' else (172 if cmd[0]=='confirm' else (173 if cmd[0]=='key' else 105+int(cmd[-1])))
        pre=f;f=step(s,f,a)
        assert not candidate.checks.audit_transition(pre,a,f),(i,ni,a,'transition audit')
    end=step(s,f,110)
    assert end.page=='DELEGATED' and end.state.vector[6]==5
    out=dict(index=i,mode=x['mode'],frames=frames,seed=case['job']['seed'],signature=candidate.interface_signature().state_sha256,original=campaign.sha(path),added=x['added'],native_selected=x['picked'],returns_to_map=end.page)
    dest=source.HERE/'paired'/out['signature'];dest.mkdir(parents=True,exist_ok=True);campaign.write(dest/path.name,out)
    print(i,x['mode'],len(frames),flush=True)
if __name__=='__main__':
    paths=[source.HERE/('ORIGINAL_'+s.replace('/','_')+'.json') for s in sys.argv[1:]] if len(sys.argv)>1 else sorted(source.HERE.glob('ORIGINAL_*.json'))
    with ProcessPoolExecutor(2) as pool:list(pool.map(run,paths))
