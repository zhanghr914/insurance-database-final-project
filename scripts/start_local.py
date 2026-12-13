"""One-command local launcher; preserves an existing demonstration database."""
from pathlib import Path
import signal,subprocess,sys,time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.db import ROOT


def main():
    subprocess.run(['docker','info'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    exists=subprocess.run(['docker','inspect','insurance-p4-local'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
    if exists:subprocess.run(['docker','start','insurance-p4-local'],check=True,stdout=subprocess.DEVNULL)
    else:subprocess.run(['docker','compose','up','-d','db'],cwd=ROOT,check=True)
    import psycopg
    for attempt in range(30):
        try:
            with psycopg.connect('postgresql://postgres@127.0.0.1:55439/insurance_final',connect_timeout=2):pass
            break
        except psycopg.OperationalError:
            if attempt==29:raise
            time.sleep(1)
    subprocess.run([sys.executable,str(ROOT/'scripts/bootstrap.py')],check=True)
    children=[subprocess.Popen([sys.executable,str(ROOT/'scripts/worker.py')]),subprocess.Popen([sys.executable,str(ROOT/'scripts/serve.py')])]
    def stop(*args):
        for child in children:child.terminate()
    signal.signal(signal.SIGINT,stop);signal.signal(signal.SIGTERM,stop)
    print('Open http://127.0.0.1:5084 — press Ctrl+C to stop the app/worker (database is retained).',flush=True)
    try:
        while all(child.poll() is None for child in children):time.sleep(1)
    finally:
        stop()
        for child in children:child.wait(timeout=30)


if __name__=='__main__':main()
