from ..endgame_search.tournament import HERE,read,write,at,step,follow,replay
from ..endgame_search.compact import build
from . import candidate as ed
def run():
    q=read(HERE/'early_keys/no-normality-f43-111.json');prefix=q['actions'][:1038]
    for card,action in (('WRAITH_FORM',127),('CATALYST',115),('BOUNCING_FLASK',124),('NOXIOUS_FUMES',120)):
        line=prefix+[111,action,172,171]
        e,s,f=at(ed,q['seed'],line);print(card,f.page,f.state.vector[:7],flush=True)
        r=follow(q['seed'],-148,0,edition=ed,explicit_actions=line,opening_record={},flavor=62,defensive=True,commit_choices=True,boss_style=6,planned_rooms=build('swap_poison'))
        r['independent_replay']=replay(r);write(HERE/'early_keys'/f'smith-{card}.json',r);print(r['peak'],r['end']['hp'],r['reason'],flush=True)
if __name__=='__main__':run()
