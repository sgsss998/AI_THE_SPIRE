"""Conservative occurrence tracking using only normalized public decisions and visible pile changes."""
from collections import Counter
from dataclasses import dataclass, replace
from hashlib import sha256
import json

from experiments.public_card_attributes_v3.attributes import Attributes

class MemoryGap(ValueError):
    pass

def need(ok, reason):
    if not ok:
        raise MemoryGap(reason)

def digest(obj):
    return sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),default=str).encode()).hexdigest()

@dataclass(frozen=True, order=True)
class Card:
    name: str
    upgraded: bool = False
    def __post_init__(self):
        need(type(self.name) is str and bool(self.name) and type(self.upgraded) is bool,'invalid public card')

@dataclass(frozen=True)
class Frame:
    run: str
    observation: str
    hand: tuple[Card,...]
    chosen: tuple[Card,...]
    draw: tuple[Card,...]  # sorted public multiset, never an actual order
    discard: tuple[Card,...]
    exhaust: tuple[Card,...]
    hand_attributes: tuple[Attributes,...]
    turn: int
    cost_context_reviewed: bool
    def __post_init__(self):
        need(type(self.run) is str and self.run and type(self.observation) is str and self.observation,
             'public stream / capture required')
        need(self.draw==tuple(sorted(self.draw)) and len(self.hand_attributes)==len(self.hand)
             and len(self.chosen)+len(self.hand)<=10 and type(self.turn) is int and self.turn>=0, 'invalid public frame')
        need(type(self.cost_context_reviewed) is bool and all(type(a) is Attributes for a in self.hand_attributes),
             'untyped visible attributes or cost context')

@dataclass(frozen=True)
class Action:
    kind: str
    row: int | None = None
    draw_counts: tuple[int,...] | None = None

@dataclass(frozen=True)
class Attested:
    card: Card
    free: bool | None = None

# In clean, reviewed opening combat these cards are intrinsically positive.
# Only accepted action types below may intervene. No exact fee is added to S.
POSITIVE=frozenset({'Dash','Strike_G','Defend_G','Backflip','Survivor'})
PLACERS=frozenset({'Setup','Forethought'})

class PublicActionMemory:
    """A single public combat stream. Unknown effects invalidate only these derived facts."""
    def __init__(self, first, *, clean_opening=False):
        need(not first.chosen,'initial frame inside hand selection')
        need(type(clean_opening) is bool,'explicit clean-opening scope required')
        need(not clean_opening or first.cost_context_reviewed,'opening has unreviewed cost modifiers')
        self.run=first.run
        self.clean=clean_opening
        self.hand=[Attested(c,a.free_once) for c,a in zip(first.hand,first.hand_attributes)]
        self.selected=[]
        self.discard=[Attested(c) for c in first.discard]
        self.exhaust=[Attested(c) for c in first.exhaust]
        self.unknown_draw=[Attested(c) for c in first.draw]
        # None denotes no position knowledge. No internal draw order is ever imported.
        self.positions=[None]*len(first.draw)
        self.placer=None
        self.current=first
        self.seen={first.observation}
        self.status='tracked'
        self.reason=None
        self.watermark=digest([first.run,first.observation])
        self.steps=0

    def _pop(self, pile, i):
        need(type(i) is int and 0<=i<len(pile),'action position absent')
        return pile.pop(i)

    def _draw(self, key):
        need(self.positions,'draw needs a confirmed shuffle or a known nonempty pile')
        card=self.positions.pop(0)
        if card is not None:
            need(card.card==key,'public top contradicted by drawn card')
        else:
            candidates=[c for c in self.unknown_draw if c.card==key]
            need(candidates,'draw conflicts with known positions or public inventory')
            if len({c.free for c in candidates})==1:
                card=candidates[0]
                self.unknown_draw.remove(card)
            else:
                # Even a single free copy amongst identical faces cannot be assigned
                # to this draw. Forget the charge on all indistinguishable unlocated copies.
                self.unknown_draw=[Attested(c.card) if c.card==key else c for c in self.unknown_draw]
                card=Attested(key)
                self.unknown_draw.remove(card)
        self.hand.append(card)

    def _place(self):
        need(self.placer is not None,'placement requires a public cast')
        mechanism=self.placer.card
        need((mechanism.name=='Forethought' and mechanism.upgraded) or len(self.selected)==1,
             'wrong number of committed cards')
        for choice in self.selected:
            if self.clean and (choice.card.name in POSITIVE or choice.card==Card('Setup',False)):
                free=True
            elif self.clean and (choice.card.name in {'Forethought','Deflect'} or choice.card==Card('Setup',True)):
                free=choice.free
            else:
                free=True if choice.free is True else None
            placed=replace(choice,free=free)
            if mechanism.name=='Setup':
                self.positions.insert(0,placed)
            else:
                self.positions.append(placed)
        self.selected=[]
        self.discard.append(replace(self.placer,free=False))
        self.placer=None

    def _shuffle(self, recycle):
        self.unknown_draw.extend(c for c in self.positions if c is not None)
        if recycle:
            self.unknown_draw.extend(self.discard)
            self.discard=[]
        self.positions=[None]*len(self.unknown_draw)

    def _apply(self, action, after):
        op,slot=action.kind,action.row
        if op in ('confirm','shuffle','recycle','observe','end'):
            need(slot is None,'row on a non-row action')
        need(after.turn==self.current.turn+int(op=='end'),'unexpected turn boundary')
        if action.draw_counts is not None:
            need(op in ('backflip','end') and type(action.draw_counts) is tuple
                 and all(type(n) is int and n>0 for n in action.draw_counts),'invalid draw witness')
        if op=='cast':
            need(self.placer is None,'nested placement')
            self.placer=self._pop(self.hand,slot)
            need(self.placer.card.name in PLACERS,'unreviewed placement')
        elif op in ('pick','pick_and_commit'):
            need(self.placer is not None,'pick outside placement')
            self.selected.append(self._pop(self.hand,slot))
            if op=='pick_and_commit':
                self._place()
        elif op=='undo':
            need(self.placer is not None,'undo outside placement')
            self.hand.append(self._pop(self.selected,slot))
        elif op=='confirm':
            self._place()
        elif op in ('play','backflip'):
            need(self.placer is None,'play during selection')
            played=self._pop(self.hand,slot)
            if op=='backflip':
                need(played.card.name=='Backflip','unknown draw effect')
                expected=min(2,10-len(self.hand),len(self.positions)+len(self.discard))
                need(len(after.hand)==len(self.hand)+expected,'draw count differs from Backflip')
                need(expected<=len(self.positions),'mixed draw/recycle requires an independent shuffle witness')
                need(action.draw_counts is None or action.draw_counts==tuple(range(len(self.positions),len(self.positions)-expected,-1)),
                     'draw witness disagrees with public membership')
                for key in after.hand[len(self.hand):]:
                    self._draw(key)
            else:
                need(played.card.name in {'Dash','Deflect','Strike_G','Defend_G'},'unreviewed ordinary play')
            self.discard.append(replace(played,free=False))
        elif op=='end':
            # Narrow reviewed ordinary end-turn path. A refill makes the previous
            # discard order immaterial; cards outside the simple fixture can retain,
            # exhaust or draw on their own and require individual effect witnesses.
            plain={'Dash','Deflect','Strike_G','Defend_G','Backflip','Forethought','Setup'}
            need(self.clean and self.placer is None and all(c.card.name in plain for c in self.hand),
                 'unreviewed end-turn effects')
            need(len(after.hand)==5 and len(self.positions)<5 and not after.discard,
                 'end-turn adapter requires the witnessed five draws and spent discard refill')
            self.discard.extend(self.hand)
            self.hand=[]
            actual_counts=[]
            for key in after.hand:
                if not self.positions:
                    need(self.discard,'missing public refill inventory')
                    self._shuffle(True)
                actual_counts.append(len(self.positions))
                self._draw(key)
            need(action.draw_counts is None or tuple(actual_counts)==action.draw_counts,
                 'end-turn refill/draw counts differ from witness')
        elif op in ('shuffle','recycle'):
            need(self.placer is None,'shuffle during placement')
            self._shuffle(op=='recycle')
        elif op!='observe':
            raise MemoryGap('unreviewed public action: '+str(op))

    def _check(self, after):
        for name,expected in [('hand',self.hand),('chosen',self.selected),('discard',self.discard),('exhaust',self.exhaust)]:
            need(getattr(after,name)==tuple(c.card for c in expected), name+' membership/order conflict')
        published=self.unknown_draw+[c for c in self.positions if c is not None]
        need(Counter(c.card for c in published)==Counter(after.draw) and len(self.positions)==len(after.draw),
             'public draw membership/count conflict')
        for row,attrs in enumerate(after.hand_attributes):
            card=self.hand[row]
            if attrs.free_once is not None:
                need(card.free is None or card.free==attrs.free_once,'history contradicts rendered fee')
                self.hand[row]=replace(card,free=attrs.free_once)

    def accept(self, before, action, after, *, evidence):
        """Caller must bind the actual consumed action, same stream and new public boundary."""
        need(self.status=='tracked','cannot resume invalid history')
        try:
            need(type(action) is Action and type(after) is Frame and before==self.current
                 and before.run==after.run==self.run,'stale or cross-run transition')
            need(after.observation not in self.seen and type(evidence) is str and evidence.strip(),'replayed or unwitnessed transition')
            need(not self.clean or after.cost_context_reviewed,'new cost modifier in restricted clean trace')
            self._apply(action,after)
            self._check(after)
            self.seen.add(after.observation)
            self.steps+=1
            self.watermark=digest([self.watermark,before.observation,action.kind,action.row,after.observation,evidence])
            self.current=after
        except (MemoryGap,TypeError,IndexError,ValueError) as exc:
            self.status='unknown'
            self.reason=str(exc)
            raise
        return self.output(after)

    def output(self, frame):
        current=self.status=='tracked' and self.current==frame
        # If history goes stale, the independently visible face still contributes.
        hand=[]
        for i,attr in enumerate(frame.hand_attributes):
            free=self.hand[i].free if current else None
            hand.append((replace(attr,free_once=free) if free is not None else attr).encode())
        placed=[]
        if current:
            for i,v in enumerate(self.positions):
                if v is not None:
                    placed.append({'card':v.card.name,'upgraded':v.card.upgraded,'from_top':i,
                                   'from_bottom':len(self.positions)-1-i,'slots':Attributes(free_once=v.free).encode()})
        return dict(hand_slots=hand,known_positions=placed if current else None,
                    selected_slots=[Attributes(free_once=c.free).encode() for c in self.selected] if current else None,
                    discard_slots=[Attributes(free_once=c.free).encode() for c in self.discard] if current else None,
                    positions_complete=current and self.clean,
                    run=frame.run,observation=frame.observation,history_status='tracked' if current else 'unknown',
                    public_chain_sha256=self.watermark if current else None,training_eligible=False)

    def draw_rows(self, frame, public_rows):
        """Bind to this caller's canonical public inventory order, never an internal draw array."""
        need(type(public_rows) in (list,tuple) and Counter(public_rows)==Counter(frame.draw),
             'policy draw rows differ from public membership')
        if self.status!='tracked' or self.current!=frame:
            return dict(slots=[Attributes().encode() for _ in public_rows],positions=None)
        pool=self.unknown_draw+[c for c in self.positions if c is not None]
        index={}
        for i,key in enumerate(public_rows):
            index.setdefault(key,[]).append(i)
        attributes={}
        for key in index:
            flags={c.free for c in pool if c.card==key}
            attributes[key]=Attributes(free_once=next(iter(flags)) if len(flags)==1 else None).encode()
        positions=[]
        for i,card in enumerate(self.positions):
            if card is None:
                continue
            slots=index[card.card]
            positions.append(dict(public_draw_index_plus_one=1+slots[0] if len(slots)==1 else None,
                                  from_top=i,from_bottom=len(self.positions)-1-i,
                                  reference_status='unique_public_row' if len(slots)==1 else 'duplicate_reference_unknown'))
        return dict(slots=[attributes[key] for key in public_rows],positions=positions)
