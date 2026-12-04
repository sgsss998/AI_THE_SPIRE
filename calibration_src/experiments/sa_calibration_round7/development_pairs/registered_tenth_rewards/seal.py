from . import capture,verify


def run():
    result=verify.run();p=capture.HERE;io=capture.io
    files={str(f.relative_to(p)):io.sha(f) for f in sorted(p.rglob('*')) if f.is_file() and '__pycache__' not in f.parts and f!=p/'FILES.json'}
    out=dict(signature=result['signature'],parent=result['parent'],files=files)
    io.write(p/'FILES.json',out);print(len(files),io.sha(p/'FILES.json'),flush=True)


if __name__=='__main__':run()
