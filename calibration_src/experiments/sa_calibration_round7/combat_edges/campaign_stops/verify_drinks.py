from . import verify_match, potion_candidate, survey
from ...match_board import verify as board
from ...shop_range.followup import effects
from ...death_family.verify import step,deep

CASES={5116051865130245511,5964225334431875857}

def test_board_drinks():
    data=[]
    for r in (k for k in verify_match.fetch() if k['seed'] in CASES):
        # The old, recorded stop comes after drinking and discarding all other bottles.
        end=r['actions'];entry=next(j for j in range(len(end)-3,len(end)) if end[j]==70)
        for drink_after_flip in (False,True):
            e,s,f,n=verify_match.replay(potion_candidate,dict(r,actions=end[:entry]))
            assert n==entry and f.page==board.original.INTRO and 70 in deep.allowed(f)
            if drink_after_flip:
                f=step(s,f,110);f=step(s,f,110);f=board.flip(s,e,f,2)
            old=board.faces(e,f);layout=board.original.read_board(e._raw,5);v=f.state.vector
            stream=tuple(effects.reader().streams(e._source._env)[0])
            f=step(s,f,70);w=f.state.vector
            assert board.faces(e,f)==old and board.original.read_board(e._raw,5)==layout
            if v[17]==effects.BREW:
                belt,hp,last=effects.expected_brew(v,0,stream)
                assert (w[17:22],w[0],tuple(effects.reader().streams(e._source._env)[0]))==(belt,hp,last)
            else:assert w[:2]==(v[0]+5,v[1]+5)
            if not drink_after_flip:
                for a in end[entry+1:]:f=step(s,f,a)
                assert f.page==board.original.INTRO and deep.allowed(f)==[110]
                f=step(s,step(s,f,110),110)
            obtained=[]
            while f.page==board.original.PLAY:
                b=board.original.read_board(e._raw,int(f.state.vector[326]))
                if b.first is None:f=board.flip(s,e,f,b.selectable[0]);b=board.original.read_board(e._raw,int(f.state.vector[326]))
                j=b.first;other=next(i for i in b.selectable if old[2*i:2*i+2]==old[2*j:2*j+2])
                prior=board.original.deck(f.state.vector);f=board.flip(s,e,f,other)
                assert board.original.deck(f.state.vector)==prior+(old[2*j:2*j+2],)
                obtained.append((j,other,int(old[2*j])))
            f=step(s,f,110)
            assert len(obtained)==5 and f.state.vector[6]==5 and deep.allowed(f)
            data.append(dict(seed=r['seed'],actions_to_entry=end[:entry],archived_tail=end[entry:],
                             after_first_flip=drink_after_flip,before=list(v[:3])+list(v[17:22]),after=list(w[:3])+list(w[17:22]),
                             first_flipped=layout.first,all_faces=old,pairs=obtained))
    assert len(data)==4
    return data

if __name__=='__main__':survey.disk.write(survey.HERE/'MATCH_DRINKS.json',test_board_drinks())
