"""Verify the initial map choices after an opening acquisition with a witnessed unchanged map UI."""
from dataclasses import replace
from experiments.common_relic193.rules import COUNTERS, relic_id
from experiments.paired_compact193.map_count import MapCountSession
from silent_env.action193 import choice_action
from silent_env.interface import InterfaceMismatch

class OpeningMap(MapCountSession):
    def _publish(self,frame):
        frame=super()._publish(frame)
        v=frame.state.vector
        if (self._columns is not None or not self._normal or frame.done or frame.page!='DELEGATED'
                or v[3:8]!=(0,1,20,5,0) or v[10:12]!=(-1,-1) or v[1761]!=2):
            return frame
        inventory=tuple((v[k],v[k+1]) for k in range(32,112,2) if v[k])
        acquired=(len(inventory)==2 and inventory[0]==(relic_id('RING_OF_THE_SNAKE'),0)
                  and COUNTERS.get(inventory[1][0])==inventory[1][1])
        if not acquired and inventory!=((relic_id('EMPTY_CAGE'),0),):
            return frame
        if v[23]!=len(inventory) or any(v[364:706]):
            raise InterfaceMismatch('Opening map inventory or rows disagree')
        xs=[]
        for x in range(7):
            room,edges=v[112+2*x:114+2*x]
            row=v[322+6*x:328+6*x]
            if not room and not edges and not any(row):
                continue
            if row!=(7,x,5,0,0,1) or room!=5 or edges!=int(edges) or not 1<=edges<=7:
                raise InterfaceMismatch('Map route and node disagree')
            for bit,destination in enumerate((x-1,x,x+1)):
                if int(edges)&(1<<bit) and not (0<=destination<7 and v[112+2*(7+destination)]>0):
                    raise InterfaceMismatch('Map route points outside the next row')
            xs.append(x)
        ids={choice_action(i) for i in range(len(xs))}
        domain={choice_action(i) for i in range(64)}
        if not xs or v[1769] not in (7,len(xs)) or any(
                {a for a in domain if mask[a]}!=ids for mask in (frame.supported_actions,frame.policy_mask) if mask is not None):
            raise InterfaceMismatch('First-map choices and number of route actions disagree')
        self._columns=tuple(xs)
        self._current=replace(frame,state=replace(frame.state,vector=v[:1769]+(len(xs),)+v[1770:]))
        return self._current
