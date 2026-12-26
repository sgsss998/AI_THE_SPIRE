"""Compare item positions, counters, card UUIDs, RNG streams, potion rights and purchases against the retail game."""
from . import edition,original,source
from ...mushroom_statue_loot import original as inherited
from ...bowl_doll_followups import paired as loot
from ...following_combat.capture import replay,step,legal
from ....background_native.offscreen_probe import RETAIL

def run(label):
    case=source.campaign.read(source.CASE);path=source.HERE/f'RETAIL_{label}.json';record=source.campaign.read(path)
    assert record['source']==RETAIL and record['physical_start']==case['packet'] and record['plan']==original.PLANS[label]
    assert record['case']==source.campaign.sha(source.CASE) and record['source_capture']==source.campaign.sha(source.HERE/'SOURCE.json')
    assert record['peer']==source.campaign.sha(inherited.HERE/'peer.py') and record['fixture_sources']['MushroomFight.java']==source.campaign.sha(source.HERE/'MushroomFight.java')
    assert [r.get('options') for r in record['event'][:2]]==[['stomp','eat'],['fight']]
    assert record['event'][2]['enemies']==['FungiBeast']*3
    for k,v in source.campaign.read(source.HERE/'SOURCE.json')['after'].items():
        observed=record['generated'][k]
        assert (list(map(int,observed)) if isinstance(v,list) else observed)==v,(label,k,v,observed)
    e,s,f=replay(edition,case['job'],case['inputs']);result=[];errors={r['at']:r['error'] for r in record['errors']}
    plan=record['plan']
    assert set(errors)=={i for i,v in enumerate(plan) if v.startswith('try')}
    for j,r in enumerate(record['rows']):
        game=loot.model(e,f);actual=loot.retail(r)
        # Neow's Lament sets -2 when spent. The shared counter representation encodes it as zero.
        neow=next((x for x in game['held'] if x[0]=='NeowsBlessing'),None)
        assert neow==['NeowsBlessing',-1] and f.state.vector[35]==0;neow[1]=-2
        if j:actual.pop('keys',None)
        loot.compare(game,actual)
        if j:
            prev=record['rows'][j-1];old=prev['deck'];assert r['deck'][:len(old)]==old
            assert r['deck'][len(old):]==([prev['cards'][int(prev['cmd'].split()[1])]] if plan[j-1].startswith('take') else [])
        a=None
        if j<len(plan):
            cmd=r['cmd'].split();assert r['label']==plan[j]
            if cmd[0]=='choose':a=game['controls'][int(cmd[1])]
            elif cmd==['proceed']:a=171
            elif cmd==['skip']:a=177
            elif cmd[:2]==['potion','discard']:a=105+int(cmd[2])
            elif cmd[:2]==['potion','use']:assert 'cannot be used' in errors[j] and 70+int(cmd[2]) not in legal(f)
            else:raise ValueError(cmd)
            if a is not None:
                prev=f;f=step(s,f,a);assert not edition.checks.audit_frame(f) and not edition.checks.audit_transition(prev,a,f)
        result.append(dict(command=r.get('cmd'),a=a,matched=game))
    assert result[-1]['matched']['screen']=='MAP'
    return dict(branch=label,frames=result,refusals=len(errors),retail=source.campaign.sha(path))

def main():
    reports=[run(label) for label in original.PLANS]
    source.campaign.write(source.HERE/'PAIRED.json',dict(signature=edition.interface_signature().state_sha256,branches=reports,
        frames=sum(len(r['frames']) for r in reports),inputs=sum(len(r['frames'])-1 for r in reports),refusals=sum(r['refusals'] for r in reports)))
if __name__=='__main__':main()
