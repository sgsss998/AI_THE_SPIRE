from . import verify,capture


def run():
    p=capture.HERE;io=capture.io;r=verify.run()
    files={str(f.relative_to(p)):io.sha(f) for f in sorted(p.rglob('*')) if f.is_file() and '__pycache__' not in f.parts and f!=p/'FILES.json'}
    io.write(p/'FILES.json',dict(signature=r['signature'],parent=r['parent'],files=files));print(len(files),io.sha(p/'FILES.json'))


if __name__=='__main__':run()
