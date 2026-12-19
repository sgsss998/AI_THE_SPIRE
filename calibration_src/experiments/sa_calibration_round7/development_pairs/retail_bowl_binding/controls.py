"""Bind the original card-reward list (whose final Bowl is outside the cards array) to physical public rows."""
from dataclasses import dataclass
from types import SimpleNamespace
from uuid import UUID
from ...event_results.session import relic_id, relics
from ...special_loot.session import SpecialLoot
from experiments.reward_ui_adapter.adapter import Unsupported

BOWL = relic_id('SINGING_BOWL')


class BindingError(ValueError):
    """The source or the model did not identify a reachable physical choice."""


def require(value, message):
    if not value:
        raise BindingError(message)


def applies(row, frame):
    game = row['before']['raw']['game_state']
    return game['screen_type']=='CARD_REWARD' and (game['screen_state'].get('bowl_available') is True
        or 'bowl' in game.get('choice_list',[]) or (frame.page=='CARD_REWARD' and 14 in frame.state.vector[322:706:6]))


@dataclass(frozen=True)
class Choice:
    native: int
    model: int
    command: str
    kind: str
    physical: int|None
    uuid: str|None=None


def menu(row, frame, engine):
    snap=row['before']['raw'];game=snap['game_state'];view=game['screen_state'];v=frame.state.vector
    require(frame.page=='CARD_REWARD' and game['screen_type']=='CARD_REWARD','Card reward screen differs')
    require('choose' in snap['available_commands'] and view.get('bowl_available') is True,'Missing original enabled Bowl')
    require(sum(r['id']=='Singing Bowl' for r in game['relics'])==sum(k==BOWL for k,_ in relics(v))==1,'Singing Bowl relic is missing or duplicated')
    names=game.get('choice_list');cards=view.get('cards')
    require(isinstance(names,list) and isinstance(cards,list) and 0<len(cards)<60,'Original card choices absent or exceed public capacity')
    require(all(isinstance(n,str) for n in names),'Malformed original choice label')
    require(len(names)==len(cards)+1 and names[-1]=='bowl' and names.count('bowl')==1,'Bowl must be the only non-card entry, after the offered cards')
    for i,card in enumerate(cards):
        require(isinstance(card,dict) and isinstance(card.get('id'),str) and isinstance(card.get('name'),str)
                and type(card.get('upgrades')) is int and isinstance(card.get('uuid'),str),'Incomplete original card identity')
        require(names[i].casefold()==card['name'].casefold(),'Displayed original card order differs from actual card objects')
        try:UUID(card['uuid'])
        except ValueError as ex:raise BindingError('Invalid original card UUID') from ex
    ids=[c['uuid'] for c in cards]
    require(len(set(ids))==len(ids) and not set(ids).intersection(c.get('uuid') for c in game['deck']),'Duplicate original physical card instance')
    require(len({(c['id'],c['upgrades']) for c in cards})==len(cards),'Identical card faces require an independent cross-game instance witness')
    owner=engine._inner.delegate._reward
    require(isinstance(owner,SpecialLoot) and owner.active and owner.bundle is not None,'Missing physical card-bundle owner')
    require(owner.provider.peek()==owner.p and owner.p.step_count==frame.engine_steps,'Stale reward access')
    try:physical=owner._read()
    except Unsupported as exc:raise BindingError('Physical reward provider rejected its source: '+str(exc)) from exc
    group=owner.bundle
    require(physical==owner.rows,'Original physical reward rows changed')
    packet=owner.provider.backend._current
    require(packet.engine_steps==frame.engine_steps and packet.raw_base==owner.p.base,'Expired physical packet')
    source=packet.choice_metadata['choices']
    locations=[j for j,r in enumerate(physical) if r[0]==1 and r[3]==group]
    bowls=[j for j,r in enumerate(physical) if r[0]==14 and r[3]==group]
    require(len(locations)==len(cards) and len(bowls)==1,'Missing or duplicated physical card/Bowl row')
    slots=locations+bowls
    shown=[(i,v[322+6*i:328+6*i]) for i in range(64) if any(v[322+6*i:328+6*i])]
    require(len(shown)==len(names) and all(pos==i for i,(pos,_) in enumerate(shown)),'Public reward rows missing, duplicated or sparse')
    result=[]
    for j,raw_index in enumerate(slots):
        kind='card' if j<len(cards) else 'bowl'
        wire=81+raw_index; rr=physical[raw_index];aid=110+j
        require(shown[j][1]==rr and rr[-1]==1 and owner.choices.get(aid)==(kind,raw_index)
                and owner._actions.get(aid)==(kind,wire) and owner.p.mask146[wire]
                and owner.provider.backend._env.is_valid(wire),'Public reward control targets the wrong physical row')
        require(source[raw_index]['source_ref']['public_slot']==raw_index and source[raw_index]['sim_action']==wire,'Physical row provenance differs')
        if kind=='card':
            native=cards[j];identity=source[raw_index]['card_identity']
            require(identity['native_id']==native['id'] and (identity['observation_id'],native['upgrades'])==rr[1:3],'Original and model card faces, upgrades or positions differ')
        result.append(Choice(aid,aid,'choose '+str(j),kind,raw_index,ids[j] if kind=='card' else None))
    back=view.get('skip_available')
    require(type(back) is bool and back==('skip' in snap['available_commands']),'Original return control disagrees with card screen')
    require(back==(owner.choices.get(177)==('back',None) and owner._actions.get(177)==('back',None)),'Public return control lacks the physical card-bundle handler')
    if back:result.append(Choice(177,177,'skip','back',None))
    ids={choice.model for choice in result}
    public={i for i,on in enumerate(frame.supported_actions) if on and (110<=i<170 or i==177)}
    native={i for i in row['legal'] if 110<=i<170 or i==177}
    require(ids==native and ids==public,'Original, physical and public selector actions disagree')
    return result


def wrap(parent):
    def forward(row,frame,engine):
        aid=row['aid']
        if not applies(row,frame) or not (110<=aid<170 or aid==177):return parent.original_action(row,frame,engine)
        try:
            table=menu(row,frame,engine)
            entries=[x for x in table if x.native==aid and x.command==row['command']]
            require(len(entries)==1,'Command or native action does not identify the requested reward')
        except BindingError as error:return None,dict(reason=str(error),native_action=aid)
        choice=entries[0]
        return choice.model,dict(native_command=choice.command,physical_row=choice.physical,kind=choice.kind,native_uuid=choice.uuid)
    def reverse(action,row,frame,engine):
        if type(action) is not int or not 0<=action<len(frame.supported_actions) or not frame.supported_actions[action]:
            return None
        if applies(row,frame) and not (110<=action<170 or action==177):
            cmd='potion use '+str(action-70) if 70<=action<75 else 'potion discard '+str(action-105) if 105<=action<110 else None
            if cmd is None or action not in row['legal']:return None
            mapped,_=parent.original_action(dict(row,aid=action,command=cmd),frame,engine)
            return cmd if mapped==action else None
        if not applies(row,frame):
            inherited=getattr(parent,'model_to_original',None)
            if inherited:return inherited(action,row,frame,engine)
            from ...deep_state.reptomancer_runner import native_retail
            api=native_retail.parent.tools()[0]
            matches=[]
            for n in row['legal']:
                command=api.from_id(n).to_command()
                if parent.original_action(dict(row,aid=n,command=command),frame,engine)[0]==action:matches.append(command)
            return matches[0] if len(matches)==1 else None
        table=menu(row,frame,engine)
        items=[x for x in table if x.model==action]
        return items[0].command if len(items)==1 else None
    def inspect(frame,engine,row):
        if not applies(row,frame):return parent.inspect(frame,engine,row)
        native=set(row['legal']);public={i for i,x in enumerate(frame.supported_actions) if x}
        matches=set();errors=[];missing=[]
        try:table=menu(row,frame,engine)
        except BindingError as exc:
            table=[];errors.append(dict(reason=str(exc),scope='Singing Bowl physical selector'))
            for number in sorted(native-public):
                if 110<=number<170 or number==177:
                    missing.append(dict(retail_action=number,model_action=number,
                                        evidence={'reason':'Original selector has no enabled control in this public slot'}))
        for choice in table:
            matches.add(choice.model)
        for number in sorted(a for a in native if not (110<=a<170 or a==177)):
            if 70<=number<75:cmd='potion use '+str(number-70)
            elif 105<=number<110:cmd='potion discard '+str(number-105)
            else:
                errors.append(dict(retail_action=number,reason='Unexpected action on original card reward'));continue
            action,detail=parent.original_action(dict(row,aid=number,command=cmd),frame,engine)
            if action is None:errors.append(dict(retail_action=number,evidence=detail))
            elif action not in public:missing.append(dict(retail_action=number,model_action=action,evidence=detail))
            else:matches.add(action)
        return dict(unbound=errors,missing=missing,unmatched_model_actions=sorted(public-matches),map_return_only_control=False,
                    declared_complete=frame.policy_mask is not None,selected_card_native_clicks=[])
    return SimpleNamespace(**dict(vars(parent),original_action=forward,inspect=inspect,model_to_original=reverse))
