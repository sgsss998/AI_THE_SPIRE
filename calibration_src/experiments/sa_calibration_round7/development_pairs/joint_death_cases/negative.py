"""Real natural before/after packets with one specific contradiction at a time."""
from . import edition,source,session
from ..following_combat.capture import replay,step

def edit(vector,index,change):
    copy=list(vector);copy[index]+=change;return tuple(copy)

def run():
    records=[]
    for i,side in ((566,0),(1054,1)):
        case=source.campaign.read(source.HERE/f'CASE_{i}.json');prefix=case['prefix']
        e,s,f=replay(edition,case['job'],prefix[:-1]);a=e._raw.raw_base
        boss=(None,session.split.HOUSE.ROWS(f.state.vector)[1])
        f=step(s,f,170);b=e._raw.raw_base
        assert session.lineage(a,b,boss,side)
        other=993+52*(2*(1-side));parent=993+52*2*side
        child=993+52*((0,2)[side]);thorns=session.FIELD['status_thorns']
        scenarios=[
            ('missing_boss',a,b,None,side),('opposite_parent',a,b,boss,1-side),
            ('no_retaliation_received',a,edit(b,other+1,3),boss,side),
            ('off_by_one_damage',a,edit(b,other+1,1),boss,side),
            ('wrong_player_hit',a,edit(b,session.FIELD['hp'],1),boss,side),
            ('nonattack_intent',edit(a,other+7,4),b,boss,side),
            ('wrong_hit_count',edit(a,other+9,1),b,boss,side),
            ('parent_not_splitting',edit(a,parent+7,-1),b,boss,side),
            ('wrong_child_hp',a,edit(b,child+1,1),boss,side),
            ('unmatched_turn',a,edit(b,902,1),boss,side),
            ('missing_thorns',edit(a,thorns,-3),b,boss,side),
            ('foreign_poison',edit(a,other+session.split.base.POISON,1),b,boss,side),
            ('unmatched_weak',a,edit(b,other+session.split.ordinary.STATUS['WEAK'],1),boss,side),
            ('wrong_sibling_id',a,edit(b,other,1),boss,side)]
        for name,x,y,z,t in scenarios:
            assert session.lineage(x,y,z,t) is None,(i,name)
        records.append(dict(index=i,matched_unmodified=True,rejected=[k for k,*_ in scenarios]))
    source.campaign.write(source.HERE/'NEGATIVE.json',dict(signature=edition.interface_signature().state_sha256,records=records))
if __name__=='__main__':run()
