"""Resolve a public card catalog without copying any player collection."""
import json
from pathlib import Path
import subprocess
import os

def cards():
    root=Path(__file__).resolve().parent
    path=root/'cards.json'
    if not path.exists():
        if (root.parent/'cards.json').is_file() and (root.parent/'hearthstone.py').is_file():
            path=root.parent/'cards.json'
        else:
            raw=subprocess.check_output(['curl','-fsSL','--max-time','120',
                'https://api.hearthstonejson.com/v1/latest/enUS/cards.json'])
            parsed=json.loads(raw)
            if not isinstance(parsed,list) or not parsed:raise ValueError('Invalid catalog')
            tmp=root/f'cards-{os.getpid()}.tmp'
            tmp.write_bytes(raw)
            tmp.replace(path)
            return parsed
    return json.loads(path.read_bytes())
