from . import model,session
import sys
def run():
    _,r=model.source()
    e,s,f=model.prefix(r,150)
    def watch(frame,event,arg):
        if frame.f_code.co_filename!=session.__file__ or frame.f_code.co_name!='publish':return None
        if event=='return':
            l=frame.f_locals;old=l.get('old');slot=l.get('slot');rows=l.get('rows');before=l.get('before');raw=l.get('raw')
            print(dict(step=l['f'].engine_steps,old=bool(old),source=bool(before),eligible=(old and old[0] is before),action=l.get('action'),targets=list(old[1]) if old else [],
                queued=l.get('queued'),discard=(session.discard(raw) if raw else None),slot=slot,body=rows[slot][:4] if rows and slot is not None else None),flush=True)
        return watch
    sys.settrace(watch)
    f=model.step(s,f,12)
    sys.settrace(None)
    env=e._source._env
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as temp:
        reader=model.build(temp,model.HERE/'types.cpp','_r7_picker_queue_inspection')
        print('callables',reader.read(env,0,10),flush=True)
    print('independent physical' ,model.pending().pending_block(env,0,10),model.live(e,s,f)['actors'][0],flush=True)
if __name__=='__main__':run()
