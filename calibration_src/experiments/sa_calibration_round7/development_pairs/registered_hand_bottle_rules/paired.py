"""Compare retail UUIDs, slot-by-slot controls, rejection side effects and subsequent card piles."""
from . import edition,source
from ..registered_setup_optional.paired import bind_cards
from ..fixed_hand_bottles.session import reader
from ...ordinary_pairs.horn import cards
from ...background_native.offscreen_probe import RETAIL

def run(path):
    d=source.campaign.read(path);cfg=d['cfg'];idx=cfg['index']
    assert d['source']==RETAIL and d['case']==source.campaign.sha(source.HERE/f'CASE_{idx}.json')
    c=source.campaign.read(source.HERE/f'CASE_{idx}.json')
    if d['branch']=='escaped':
        pre,used,escaped=d['rows']
        assert len(d['rows'])==3 and used['screen']=='HAND_SELECT' and used['witness']['room']=='MonsterRoom'
        assert used['inventory'][0][:3]==['SmokeBomb',True,True] and used['witness']['enemies'][0]['enemy_type']=='NORMAL'
        assert escaped['screen']=='COMBAT_REWARD' and not escaped['menu']['rewards']
        return dict(physical_control=d['branch'],inputs=cfg['commands'],opponent=used['witness']['enemies'][0],result=escaped['screen'],loot=escaped['menu']['rewards'])
    e,s,f=source.replay(edition,c['job'],c['prefix'][:-1])
    lookup={};checks=[];names=e._source._backend.CARD_IDS
    for k,row in enumerate(d['rows']):
        w=row['witness'];cmd=row['command'];ui=row['screen']
        assert w['room']=='MonsterRoomBoss' and w['enemies'][0]['enemy_type']=='BOSS'
        if ui=='HAND_SELECT':
            assert not f.action_gaps and f.policy_mask==f.supported_actions and s.real_action_mask(frame_id=f.frame_id)==f.policy_mask,(idx,cmd,f.action_gaps)
        v=f.state.vector
        assert (w['hp'],w['max_hp'],w['block'],w['energy'])==(v[0],v[1],v[900],v[901]),(idx,cmd,(w['hp'],w['block'],w['energy']),(v[0],v[900],v[901]))
        enemy=w['enemies'][0]
        assert (enemy['hp'],enemy['block'],not enemy['gone'])==(v[994],v[996],bool(v[999]))
        assert (w['belt'][0]=='SmokeBomb')==bool(v[17])
        assert not edition.checks.audit_frame(f)
        h,discard,draw=cards(e)[:3];ex=reader().exhaust(e._source._env)
        pick=()
        if ui=='HAND_SELECT':
            order=e._raw.hand_order
            pick=tuple(h[i] for i in order.selected)
            h=tuple(h[i] for i in order.remaining)
            assert row['menu']['max_cards']==1 and not row['menu']['can_pick_zero']
            assert ('confirm' in row['rights'])==bool(pick)
            usable={105+i for i,p in enumerate(row['inventory']) if p[2]}
            assert not any(p[1] for p in row['inventory'])
            usable.update(range(110,110+len(h)))
            if pick:usable.update((172,179))
            assert sorted(usable)==source.legal(f)
            bind_cards(lookup,pick,w['selected'],names,False)
        for name,pile in [('hand',h),('discard',discard),('draw',draw),('exhaust',ex)]:
            bind_cards(lookup,pile,w[name],names,k==0)
        fields=cmd.split()
        a=None
        if fields[0]=='play':a=c['action']
        elif fields[0]=='potion':a=105+int(fields[2])
        elif fields[0] in ('choose','replace'):a=110+int(fields[1])
        elif fields[0]=='confirm':a=172
        elif fields[0]=='undo':a=179
        elif fields[0]=='reject':
            assert any(r['at']==k and 'cannot be used' in r['error'] for r in d['errors'])
            assert row['witness']==d['rows'][k+1]['witness'] and not f.supported_actions[70+int(fields[3])]
        checks.append(dict(command=cmd,action=a,rights=source.legal(f),hand=[r[1] for r in h],
                           picked=[r[1] for r in pick],belt=w['belt'],hp=w['hp'],energy=w['energy'],block=w['block']))
        if a is not None:
            before=f;assert f.supported_actions[a]
            f=source.step(s,f,a)
            assert not edition.checks.audit_transition(before,a,f)
    return dict(uuid_to_instance=lookup,checks=checks)

if __name__=='__main__':
    for path in sorted(source.HERE.glob('RETAIL_*_*.json')):
        result=run(path)
        result.update(retail=source.campaign.sha(path),signature=edition.interface_signature().state_sha256)
        source.campaign.write(path.with_name(path.name.replace('RETAIL_','PAIRED_')),result)
        print(path.name,flush=True)
