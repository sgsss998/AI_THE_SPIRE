"""Compare the delayed effect, selectable physical cards and subsequent engine response."""
from .. import source
from ...registered_setup_optional.paired import bind_cards
from ...fixed_hand_bottles.session import reader as read_fixed
from ...elite_modifiers.paired_orders import POTIONS
from ....ordinary_pairs.horn import cards
from ....background_native.offscreen_probe import RETAIL
from ....ordinary_pairs.brew.session import START, reader as read_brew
from . import edition

def convert(cmd):
    words=cmd.split()
    if words[0]=='play':return int(words[1])-1+(10*(int(words[2])+1) if len(words)==3 else 0)
    if words[0]=='potion':
        slot=int(words[2])
        if words[1]=='discard':return 105+slot
        return 70+slot if len(words)==3 else 75+5*int(words[3])+slot
    if words[0]=='choose':return 110+int(words[1])
    if words[0]=='confirm':return 172

def run(path):
    real=source.campaign.read(path);cfg=real['cfg'];i=cfg['index']
    assert real['source']==RETAIL and real['case']==source.campaign.sha(source.HERE/f'CASE_{i}.json')
    c=source.campaign.read(source.HERE/f'CASE_{i}.json')
    e,s,f=source.replay(edition,c['job'],c['prefix'][:-1])
    ids={};rows=[];names=e._source._backend.CARD_IDS
    for k,r in enumerate(real['rows']):
        w=r['witness'];ui=r['screen'];cmd=r['command'];v=f.state.vector;legal=source.legal(f)
        assert not edition.checks.audit_frame(f),(cmd,edition.checks.audit_frame(f))
        assert (w['hp'],w['max_hp'],w['block'],w['energy'])==(v[0],v[1],v[900],v[901]),(cmd,w['hp'],w['block'],w['energy'],v[0],v[900],v[901])
        assert [POTIONS.get(int(x),'Potion Slot') for x in v[17:19]]==w['belt']
        if w.get('potion_rng'):assert list(map(int,w['potion_rng']))==list(read_brew().stream(e._source._env))
        if k==0 or k==len(real['rows'])-1:
            player=source.physical.snapshot(e,f)['player']
            for orig,model in [('Regeneration','regen'),('Strength','strength'),('Dexterity','dexterity'),('Artifact','artifact')]:
                assert w['powers'].get(orig,0)==player.get('status_'+model,0),(cmd,'power',orig,w['powers'],player)
        hand,discard,draw=cards(e)[:3];picked=()
        for j,en in enumerate(w['enemies']):
            pos=993+52*j
            assert (en['hp'],en['block'],not en['gone'])==(v[pos+1],v[pos+3],bool(v[pos+6])),(cmd,en,v[pos:pos+7])
        if ui=='CARD_REWARD':
            choices=e._raw.choice_metadata['choices']
            offered=[names[int(x['parameters'][0])-1] for x in choices if x['kind_name']=='CARD']
            retail=[x['id'] for x in r['menu']['cards']]
            assert offered==retail,(cmd,offered,retail)
            assert source.legal(f)==list(range(110,110+len(retail)))+([177] if 'skip' in r['rights'] else []),(cmd,source.legal(f),retail)

        if ui=='HAND_SELECT':
            layout=e._inner.delegate._layout if f.page=='SETUP_HAND' else e._raw.hand_order
            picked=tuple(hand[j] for j in layout.selected);hand=tuple(hand[j] for j in layout.remaining)
            bind_cards(ids,picked,w['selected'],names,False)
            expected=set()
            for slot,(_,use,drop,aimed) in enumerate(r['inventory']):
                if drop:expected.add(105+slot)
                if use and not aimed:expected.add(70+slot)
                elif use:expected.update(75+5*j+slot for j,en in enumerate(w['enemies']) if not en['gone'])
            assert set(a for a in legal if 70<=a<110)==expected,(i,cmd,legal,expected,f.action_gaps)
            assert not f.action_gaps and f.policy_mask==f.supported_actions,(i,cmd,f.action_gaps)
            assert (172 in legal)==('confirm' in r['rights'])
        for n,pile in [('hand',hand),('draw',draw),('discard',discard),('exhaust',read_fixed().exhaust(e._source._env))]:
            bind_cards(ids,pile,w[n],names,k==0)
        aid=convert(cmd);q=list(v[START:START+50]);nr=w['queue']
        codes=[int(x) for x in q if x]
        # A queued UI-only relic animation is immaterial; its following heal must remain after the drink effect.
        if codes:
            assert nr
            if codes[-1] in edition.HEALS or (codes[-1]//6 in [k for k,name in POTIONS.items() if name=='BlessingOfTheForge'] and codes[-1]%6==1):
                heal=next((j for j,a in enumerate(nr) if a==['HealAction',5,-1]),-1)
                assert heal>0 and nr[heal-1][0]=='RelicAboveCreatureAction'
            elif codes[-1] < 512:assert nr[-1][0] in ('GamblingChipAction','ApplyPowerAction','GainBlockAction','GainEnergyAction')
            else:assert nr[-1][0] in ('ObtainPotionAction','GivePotionAction')
        rows.append(dict(command=cmd,action=aid,screen=ui,hp=w['hp'],powers=w['powers'],selected=[x[1] for x in picked],
                         original_queue=nr,model_queue=codes,rights=legal))
        if aid is not None:
            before=f;assert aid in legal,(cmd,legal)
            f=source.step(s,f,aid)
            assert not edition.checks.audit_transition(before,aid,f),(i,cmd,edition.checks.audit_transition(before,aid,f))
    return dict(index=i,signature=edition.interface_signature().state_sha256,case=c['source_route'],
                retail=source.campaign.sha(path),object_ids=ids,rows=rows)

if __name__=='__main__':
    import sys
    for p in sys.argv[1:]:
        path=source.HERE/p
        try:
            result=run(path)
            source.campaign.write(edition.HERE/p.replace('OTHER','PAIR'),result)
            print(p,'ok',flush=True)
        except Exception as exc:
            import traceback
            traceback.print_exc()
