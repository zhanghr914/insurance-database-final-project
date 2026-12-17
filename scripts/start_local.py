"""One-command local launcher; preserves an existing demonstration database."""
from pathlib import Path
import signal,subprocess,sys,time
import importlib
import importlib.metadata
import platform
import sysconfig
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def check_python():
    """Validate the explicitly tested ordinary CPython interpreter range."""
    if (platform.python_implementation() != 'CPython'
            or not (3, 11) <= sys.version_info[:2] < (3, 16)
            or sysconfig.get_config_var('Py_GIL_DISABLED')):
        raise SystemExit('Use ordinary CPython 3.11, 3.12, 3.13, 3.14 or 3.15. Other versions, PyPy and free-threaded builds have not been verified.')


def check_environment():
    """Check the active requirements profile before starting or reusing a venv."""
    check_python()
    try:
        from packaging.requirements import Requirement
        for line in (ROOT/'requirements.txt').read_text(encoding='utf-8').splitlines():
            line=line.strip()
            if not line or line.startswith('#'):
                continue
            requirement=Requirement(line)
            if requirement.marker and not requirement.marker.evaluate():
                continue
            if importlib.metadata.version(requirement.name) not in requirement.specifier:
                raise RuntimeError('Dependency version does not match requirements.txt: '+requirement.name)
            if requirement.name == 'psycopg' and 'binary' in requirement.extras:
                if importlib.metadata.version('psycopg-binary') not in requirement.specifier:
                    raise RuntimeError('The psycopg binary dependency does not match requirements.txt.')
        for name in ('flask','sqlalchemy','psycopg','numpy','scipy','sklearn','joblib','requests','bs4','waitress'):
            importlib.import_module(name)
    except Exception as error:
        print('Environment setup required: '+str(error),file=sys.stderr)
        return False
    return True


def main():
    check_python()
    if not check_environment():
        raise SystemExit('Install the active requirements.txt profile with this interpreter before starting.')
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


if __name__=='__main__':
    if sys.argv[1:] == ['--check-python']:
        check_python()
        print('Supported interpreter: '+platform.python_version())
    elif sys.argv[1:] == ['--check-environment']:
        raise SystemExit(0 if check_environment() else 1)
    else:
        main()
