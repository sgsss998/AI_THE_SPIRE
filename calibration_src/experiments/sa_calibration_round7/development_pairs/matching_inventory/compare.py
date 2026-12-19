"""Compare every actual original decision saved by the controlled peer, including slot identity, menu and payout."""
import json
from pathlib import Path
from functools import lru_cache
from collections import Counter
from experiments.ordinary_reward_hooks193.audit import dump
from ... import campaign
from ...shop_range.audit import REL,POT
from ...event_results.session import deck,relics
from ...match_board.observation import faces
from ..following_combat.capture import replay,step,legal
from . import positions,retail,session,edition

@lru_cache
def identifiers():
    tab={'relics':session.rules['observed_relics'],'potions':session.rules['observed_belt']}
    rows={k:dict((name,retail.lookup(k,name)) for name in names) for k,names in tab.items()}
    classes=dump(tuple(kind+'.'+cls for kind,entries in rows.items() for cls in entries.values()))
    return {kind:{name:next(line.split('LDC ',1)[1] for line in classes[kind+'.'+cls]['<init>()V'] if ' LDC ' in line)
                  for name,cls in entries.items()} for kind,entries in rows.items()}

def check(i):
    p=positions.HERE;c=campaign.read(p/f'CASE_{i}.json');o=campaign.read(p/f'RETAIL_{i}.json');sim=campaign.read(p/f'BRANCHES_{i}.json')
    assert o['source_case']==campaign.sha(p/f'CASE_{i}.json') and o['source']==session.rules['source']
    assert o['comparison']['original_tiles']==c['layout'] and o['initial']['deck']==c['deck']
    e,s,f=replay(edition,c['job'],c['prefix']);names=e._source._backend.CARD_IDS;ids=identifiers();count=0;commands=[]
    phases=[session.board.INTRO,session.board.RULES];previous=None
    for recorded in o['rows']:
        v=f.state.vector;assets=[ids['potions'][POT[n]] if n else 'Potion Slot' for n in v[17:17+int(v[16])]]
        assert list(v[:3])==recorded['hp'] and [[names[a-1],up] for a,up in deck(v)]==recorded['deck'],(i,count,'deck or resources')
        assert [[ids['relics'][REL[r]],n-1] for r,n in relics(v)]==recorded['relic_counters'],(i,count,'relics')
        assert assets==[a for a,b,d in recorded['belt']],(i,count,'belt',assets,recorded['belt'])
        allowed={105+j for j,x in enumerate(recorded['belt']) if x[2]}
        allowed|={70+j for j,x in enumerate(recorded['belt']) if x[1]}
        if f.page==session.board.PLAY:
            b=session.board.read_board(e._raw,e._match_game.attempts)
            assert recorded['options']==['card'+str(j) for j in b.selectable]
            assert recorded['board']['attempts']==b.attempts
            if len(recorded['options'])==12:assert recorded['board']['actual']==[card for card,up in c['layout']]
            allowed.update(b.bindings())
        else:
            assert f.page in phases and recorded['options']==(['continue'] if f.page==phases[0] else ['play'])
            allowed.add(110)
        assert f.policy_mask==f.supported_actions and set(legal(f))==allowed and not f.action_gaps,(i,count,allowed,legal(f))
        sent=recorded.get('sent')
        count+=1
        if sent is None:continue
        if sent.startswith('potion discard '):a=105+int(sent.rsplit(' ',1)[-1])
        elif sent.startswith('choose '):a=110+int(sent.rsplit(' ',1)[-1])
        else:raise ValueError(sent)
        if 'clicked' in recorded:
            assert b.bindings()[a]-81==recorded['clicked']
        commands.append(a);f=step(s,f,a)
    assert len(sim['pairs'])==132 and all(j['returned_to_map'] for j in sim['closings'])
    return dict(index=i,seed=c['seed'],native_file_sha256=campaign.sha(p/f'RETAIL_{i}.json'),model_file_sha256=campaign.sha(p/f'BRANCHES_{i}.json'),
                native_rows=count,native_inputs=commands,upgraded_pairs=sum(bool(x[2] and x[2][1]) for x in sim['pairs']),pairs=132,
                native_drop_actions=[a for a in commands if 105<=a<110],native_payout=o['comparison']['acquired'],
                physical_cells=c['layout'],observed_wallet=o['comparison']['resources_after'],complete=True)

if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser();cli.add_argument('indices',type=int,nargs='*');args=cli.parse_args();folder=positions.HERE
    wanted=campaign.read(folder/'POSITIONS.json')['indices']
    ids=args.indices or wanted;data=[check(i) for i in ids]
    if len(ids)==len(wanted) and set(ids)==set(wanted):
        campaign.write(folder/'PARITY.json',dict(signature=edition.interface_signature().state_sha256,case_count=len(ids),
            native_decision_rows=sum(r['native_rows'] for r in data),native_inputs=sum(len(r['native_inputs']) for r in data),
            ordered_pairs=sum(r['pairs'] for r in data),retail_jar=session.rules['source'],rows=data,retail_entity_ids=identifiers()))
    print('compared',len(data),sum(len(r['native_inputs']) for r in data),flush=True)
