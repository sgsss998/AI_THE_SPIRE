"""Bind a fungal death to the actual spore, Horn draw or Corpse Explosion at that decision."""
from dataclasses import replace
from silent_env.interface import InterfaceMismatch
from ..combat_edges.residual import session as spores
from ..deep_state.fungal_parasite import session as rooms
from ..death_family import session as family
from . import horn,horn_shuffle

ROWS=horn.ROWS
BLAST=family.STATUS['CORPSE_EXPLOSION']
DAGGERS=family.schema()['enums']['CardId']['DAGGER_SPRAY']+1
PLAYER=next(b for b in family.schema()['base_blocks'] if b['name']=='player')
FIELD={v['name']:PLAYER['offset']+i for i,v in enumerate(PLAYER['fields'])}

def actor_key(v,actors):
    return (v[3:10],tuple((m['id'],m['max']) for m in actors),tuple(i for i,m in enumerate(actors) if m['hp']==0))

def vulnerable_damage(old,new,was):
    return (new==old if was else new==int(old*1.5))

def horn_receipt(prev,f,a,old,new,w,initial,final):
    if not w['has_horn'] or not 10<=a<60:return None
    victim,source=divmod(a-10,10)
    if all(m['id']!='FUNGI_BEAST' for m in w['rows']):
        dead=family.casualties(f,dict(w,has_horn=False))
        if (not dead or dead[1] or victim not in dead[0] or
                not horn_shuffle.gain(prev,f,source,victim,old,new,initial,final)):return None
        return victim
    j=spores.spore_slot(f,dict(w,has_horn=False))
    if j is None or j!=victim or len(w['rows'])!=2 or not spores.observed_spores(prev,f,j,None):return None
    v,b=prev.state.vector,f.state.vector;other=1-j
    if w['rows'][other]['id']!='FUNGI_BEAST':return None
    before=ROWS(v)[other];after=ROWS(b)[other]
    if not vulnerable_damage(before[8],after[8],v[spores.VULN]) or after[:8]+after[9:]!=before[:8]+before[9:]:return None
    normalized=list(b);normalized[993+other*52+8]=before[8]
    observed=replace(f,state=replace(f.state,vector=tuple(normalized)))
    if not (horn.gain(prev,observed,source,j,old,new) or horn_shuffle.gain(prev,observed,source,j,old,new,initial,final)):return None
    return j

def blast_receipt(prev,f,a,old,new,w):
    if (not 0<=a<10 or a>=len(old[0]) or w['has_horn'] or len(w['rows'])!=2 or
            [m['id'] for m in w['rows']]!=['SHELLED_PARASITE','FUNGI_BEAST']):return None
    card=old[0][a];v,b=prev.state.vector,f.state.vector
    if (card[0]!=DAGGERS or card[2:6]!=(0,1,1,0) or v[901]!=b[901]+1 or
            old[0][:a]+old[0][a+1:]!=new[0] or old[1]+(card,)!=new[1] or old[2:]!=new[2:]):return None
    if (v[3:10]!=b[3:10] or v[:3]!=b[:3] or v[902]!=b[902] or f.engine_steps!=prev.engine_steps+1 or
            any(v[FIELD['status_'+n]] for n in ('strength','weak','double_damage')) or
            not spores.observed_spores(prev,f,1,None)):return None
    live,dead=ROWS(v)[:2];survivor,retired=ROWS(b)[:2]
    if (live[3]<8 or live[family.STATUS['VULNERABLE']] or dead[family.STATUS['VULNERABLE']] or
            dead[3] or not 4<dead[1]<=8 or dead[BLAST]!=1 or card[6]!=0 or
            live[0]!=rooms.PARASITE or dead[0]!=rooms.FUNGI or dead[2]!=retired[2] or
            dead[10:]!=retired[10:] or retired[4:10]!=(1,0,0,0,0,0)):return None
    damage=dead[2];residual_block=live[3]-8
    if (survivor[0]!=live[0] or survivor[2]!=live[2] or survivor[10:]!=live[10:] or
            survivor[1]!=live[1]-max(0,damage-residual_block) or survivor[3]!=max(0,residual_block-damage)
            or not vulnerable_damage(live[8],survivor[8],v[spores.VULN])):return None
    return 1

def attach(owner):
    node=owner
    while not isinstance(node,family.r3.TransitionSession):
        node=next((vars(node)[k] for k in ('delegate','base','owner') if k in vars(node)),None)
        if node is None:raise InterfaceMismatch('Missing combat decisions')
    pages=node.pages
    if pages._source is not None:raise InterfaceMismatch('Install before entering the game')
    previous=pages._publish;recent=None;proof=None
    def publish(f):
        nonlocal recent,proof
        prev=pages._source;prior=recent;recent=None
        out=previous(f);v=f.state.vector;e=pages._backing;raw=e._raw
        if (f.done or f.page!='DELEGATED' or v[5:8]!=(20,9,1) or
                not (v[993] in (rooms.FUNGI,rooms.PARASITE) and v[1045]==rooms.FUNGI or horn.HORN in v[32:112:2])
                or raw is not e._source._current or raw.engine_steps!=f.engine_steps or
                raw.raw_base[993:1253]!=v[993:1253]):proof=None;return out
        w=family.r3.ordinary.observer().inspect(e._source._env)
        positions=list(range(len(w['rows'])))
        if (w['steps']!=f.engine_steps or w['input']!=1 or w['queue'] or w['physical_order']!=positions
                or not 2<=len(positions)<=5 or w['has_specimen'] or not w['in_battle'] or not w['undecided']
                or any(w[k] for k in ('card_queue','turn_ended','end_queued','over'))):proof=None;return out
        physical=horn.cards(e)
        random=horn_shuffle.stream(e._source._env) if w['has_horn'] else None
        recent=(f,physical,random)
        rows=w['rows'];current=ROWS(v)
        if any((r[0],r[1],r[2],r[3])!=(family.MONSTERS[m['id']]+1,m['hp'],m['max'],m['block'])
               or m['targetable']!=bool(r[6]) or any(m[k] for k in ('half_dead','escaping','will_escape'))
               for m,r in zip(rows,current)):proof=None;return out
        if not 0<w['alive']<len(positions):proof=None;return out
        key=actor_key(v,rows)
        if proof!=key:
            proof=None
            a=getattr(pages,'_last_action',None)
            if prior is None or prior[0] is not prev or not isinstance(a,int) or not prev.supported_actions[a]:return out
            j=horn_receipt(prev,f,a,prior[1],physical,w,prior[2],random) if w['has_horn'] else blast_receipt(prev,f,a,prior[1],physical,w)
            if j is None or j not in key[-1]:return out
            proof=key
        if (f.action_gaps or f.policy_mask!=f.supported_actions or
                not family.checked_bindings(f,raw,e._source._env,set(key[-1]),False)):return out
        values=list(out.state.vector)
        for j in key[-1]:
            if prev is not None and ROWS(prev.state.vector)[j][1]==0:
                values[1003+52*j:1045+52*j]=[0]*42
        pages.phase=family.r3.phase.CLEAR
        pages._current=replace(out,state=replace(out.state,vector=tuple(values)),supported_actions=f.supported_actions,
                               policy_mask=f.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish
    return owner
