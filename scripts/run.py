from pathlib import Path
import os,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import create_app

if __name__=='__main__':
    create_app().run(host=os.environ.get('APP_HOST','127.0.0.1'),port=int(os.environ.get('PORT','5084')),debug=False)
