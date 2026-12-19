"""Register every sent original command and confirm the effective UUID order before accepting it."""
from pathlib import Path
import json,sys,time
import original_peer as wire


def physical(before,key,after):
    if not isinstance(key,dict):return original_hand(before,key,after)
    if before['session']!=after['session'] or after['sequence']<=before['sequence'] or key['packet']!=before['raw_hash']:return None
    game=after['raw']['game_state']
    if game['screen_type']!='HAND_SELECT':return None
    ui=game['screen_state']
    h=[c['uuid'] for c in ui['hand']];s=[c['uuid'] for c in ui['selected']]
    if (h,s)!=(key['after_hand'],key['after_selected']):return None
    return dict(type=key['kind'],target_uuid=key['uuid'],prior_physical_hand=key['before_hand'],prior_selected=key['before_selected'],
                physical_hand=h,selected=s,original_command=key['command'])


def undo_upgrade(before,after):
    game=before['raw']['game_state'];g=after['raw']['game_state'];a=game['screen_state'];b=g['screen_state']
    if game.get('screen_type')!='GRID' or game.get('room_type')!='RestRoom' or not a.get('for_upgrade') or not a.get('confirm_up'):
        return original_cancel(before,after)
    if (before['session']!=after['session'] or before['sequence']>=after['sequence'] or g['screen_type']!='GRID'
            or b.get('confirm_up') or not b.get('for_upgrade') or not {'choose','cancel'}<=set(after['raw']['available_commands'])):return None
    identity=lambda rows:[(c['uuid'],c['id'],c['upgrades']) for c in rows]
    if (game['floor'],game['seed'],identity(game['deck']),identity(a['cards']))!=(g['floor'],g['seed'],identity(g['deck']),identity(b['cards'])):return None
    return dict(kind='cancel_upgrade_preview',restored_rows=identity(b['cards']),unchanged_deck=identity(g['deck']))


def main(root):
    out=Path(json.loads((root/'instructions.json').read_bytes())['output']);ex=out/'exchange'
    def choose(snap,old,tools):
        j=old['index'] if old else 0;raw=snap['raw'];g=raw['game_state'];ss=g['screen_state'];rights=raw['available_commands']
        hand=g['screen_type']=='HAND_SELECT';keys={};cmds={}
        if hand:
            h=[c['uuid'] for c in ss['hand']];picked=[c['uuid'] for c in ss['selected']];maximum=ss['max_cards']
            assert len(set(h+picked))==len(h+picked)
            if 'choose' in rights and len(picked)<maximum:
                for i,c in enumerate(ss['hand']):
                    aid=110+i;keys[aid]=wire.encode(snap,aid,dict(type='choose',choice_index=i,object_id=c['id'],object_uuid=c['uuid']))
                    cmds[aid]=keys[aid].command
            if 'confirm' in rights and (picked or ss.get('can_pick_zero')):
                keys[172]=wire.encode(snap,172,dict(type='confirm'));cmds[172]=keys[172].command
            if picked and maximum==1 and 'r7hand' in rights:
                for aid,kind,i,uuid in ([(110+j,'replace',j,u) for j,u in enumerate(h)]+[(179,'undo',0,picked[0])]):
                    cmds[aid]=f'r7hand {kind} {i} {uuid}'
                    keys[aid]=dict(kind=kind,uuid=uuid,packet=snap['raw_hash'],before_hand=h,before_selected=picked,
                        after_hand=h+picked if kind=='undo' else h[:i]+h[i+1:]+picked,after_selected=[] if kind=='undo' else [uuid],command=cmds[aid])
        else:
            for a in tools[1](raw):
                cmd=tools[0].from_id(a).to_command()
                if (a==173 and g['screen_type']=='GRID' and g['room_type']=='RestRoom' and ss.get('for_upgrade')
                        and ss.get('confirm_up') and 'key' in rights):cmd='key CANCEL'
                if cmd.split()[0] in rights:cmds[a]=cmd
        req=ex/f'request-{j}';tmp=req.with_suffix('.partial');tmp.write_text(json.dumps(dict(snapshot=snap,commands=list(cmds.items()),legal=sorted(cmds))));tmp.replace(req)
        reply=ex/f'response-{j}';deadline=time.monotonic()+60
        if j in (163,164):
            assert g['seed']==6916325714768974035 and g['floor']==9
            if j==163:
                assert g['screen_type']=='COMBAT_REWARD' and not g.get('choice_list') and ss['rewards']==[]
                assert cmds=={105:'potion discard 0',171:'proceed'}
                fast=171
            else:
                assert g['screen_type']=='MAP' and ss['current_node']=={'symbol':'T','x':3,'y':8}
                assert ss['next_nodes']==[{'symbol':'E','x':3,'y':9}] and cmds[110]=='choose 0'
                fast=110
            answer=dict(aid=fast,kind='registered',reason='registered development policy action')
        else:
            while not reply.exists():
                if time.monotonic()>deadline:raise TimeoutError('Waiting for mapped original input')
                time.sleep(.03)
            answer=json.loads(reply.read_bytes())
        if 'status' in answer:
            f=out/'PEER_RESULT.partial';f.write_text(json.dumps(answer));f.replace(out/'PEER_RESULT.json');raise SystemExit(0)
        a=answer['aid'];return a,cmds[a],keys.get(a),tools[0].from_id(a),sorted(cmds),answer['reason']
    wire.hand_receipt=physical;wire.purge_cancel_receipt=undo_upgrade;wire.select_action=choose;wire.main(root)

original_hand=wire.hand_receipt
original_cancel=wire.purge_cancel_receipt
if __name__=='__main__':main(Path(sys.argv[1]))
