"""One public click selects a permanent-deck card; only confirm commits backend action."""
from dataclasses import dataclass,replace

@dataclass(frozen=True)
class Grid:
    options:tuple   # displayed card ID, upgrades, permanent deck row
    task:str
    pending:int|None=None

    def __post_init__(self):
        if self.task not in ("upgrade","remove") or not 0<len(self.options)<=60:
            raise ValueError("unreviewed grid")
        if len({row[2] for row in self.options})!=len(self.options):
            raise ValueError("ambiguous permanent-deck mapping")

    def input(self, action):
        if type(action) is not int:raise ValueError("integer action required")
        if self.pending is None and 110<=action<110+len(self.options):
            return replace(self,pending=action-110),None
        if self.pending is not None:
            if action==173:return replace(self,pending=None),None
            if action==172:return None,81+self.pending
        raise ValueError("not an audited grid action")

    def public_rows(self):
        return [(identity,upgrades,203+deck_slot,int(i==self.pending))
                for i,(identity,upgrades,deck_slot) in enumerate(self.options)]
