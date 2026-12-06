from . import adapter,sample as s


def run():
    ed=adapter.wrap(s.base);result=[]
    for count,expected in ((102,[70,105,110,111,171]),(103,[70,105,171])):
        for action in expected:
            e,owner,f=s.position(ed,count);old=f.state.vector
            assert s.legal(f)==expected and not f.action_gaps
            first=s.effects.reader().streams(e._source._env)[0]
            new=s.step(owner,f,action);v=new.state.vector
            last=s.effects.reader().streams(e._source._env)[0]
            assert not ed.checks.audit_frame(f) and not ed.checks.audit_transition(f,action,new)
            if action==70:
                assert s.effects.expected_brew(old,0,first)==(v[17:22],v[0],last)
                assert old[322:706]==v[322:706] and old[:17]==v[:17] and old[22:112]==v[22:112]
            result.append(dict(index=count+1,action=action,rights=expected,next_rights=s.legal(new),before=old[:25],state=v[:25],
                               before_rows=old[322:340],after_rows=v[322:340],before_rng=first,after_rng=last))
            print(count+1,action,new.page,v[17:19],last,flush=True)
    s.campaign.write(s.HERE/'BRANCHES.json',result)
if __name__=='__main__':run()
