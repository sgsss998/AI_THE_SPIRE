from pathlib import Path
import json,os,selectors,sys,time


def run(root):
    plan=json.loads((root/'plan').read_text())
    wire=selectors.DefaultSelector();wire.register(sys.stdin,selectors.EVENT_READ)
    begin=False;rows=[];sent=[];buf=bytearray();queried=0
    def result(status):
        events=[json.loads(x) for x in (root/'timeline').read_text().splitlines()] if (root/'timeline').exists() else []
        tmp=root/'result.tmp';tmp.write_text(json.dumps(dict(status=status,rows=rows,sent=sent,events=events)));tmp.replace(root/'result')
    def act(command):
        sent.append(dict(command=command,ns=time.monotonic_ns(),ms=time.time_ns()//1000000));print(command,flush=True)
    print('ready',flush=True);until=time.monotonic()+70
    while time.monotonic()<until:
        if time.monotonic()-queried>.18:
            print('state',flush=True);queried=time.monotonic()
        if not wire.select(.015):continue
        buf.extend(os.read(sys.stdin.fileno(),65536))
        while b'\n' in buf:
            line,_,buf=buf.partition(b'\n')
            try:p=json.loads(line)
            except ValueError:continue
            if not p.get('ready_for_command'):continue
            if not p.get('in_game'):
                if not begin and 'start' in p.get('available_commands',[]):
                    print('start THE_SILENT 20 '+plan['display'],flush=True);begin=True
                continue
            g=p['game_state'];s=g['screen_type'];opts=g.get('choice_list') or []
            if g['floor']!=9 or s not in ('COMBAT_REWARD','MAP'):continue
            keyfile=root/'keys';key=json.loads(keyfile.read_bytes())[2] if keyfile.exists() else None
            row=dict(screen=s,options=opts,keys=key,hp=g['current_hp'],max_hp=g['max_hp'],gold=g['gold'],
                     belt=[[t['id'],t['can_use'],t['can_discard']] for t in g['potions']],controls=p['available_commands'])
            if not rows or row!=rows[-1]:rows.append(row)
            if not sent and s=='COMBAT_REWARD' and opts==['relic','sapphire_key']:
                act('choose 1')
            elif len(sent)==1 and s=='COMBAT_REWARD' and opts==[]:
                act(plan['follow'])
            elif len(sent)==2 and ((plan['follow']=='proceed' and s=='MAP') or
                    (plan['follow']=='potion discard 0' and row['belt'][0][0]=='Potion Slot')) and key:
                if not (root/'timeline').is_file():continue
                result('settled');return
    result('incomplete')
if __name__=='__main__':run(Path(sys.argv[1]))
