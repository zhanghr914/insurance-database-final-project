"""WSGI server for local demonstration; no debugger or public bind by default."""
from pathlib import Path
import os,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from waitress import serve
from app import create_app
if __name__=='__main__':
    serve(create_app(),host=os.environ.get('APP_HOST','127.0.0.1'),port=int(os.environ.get('PORT','5084')),threads=4)
