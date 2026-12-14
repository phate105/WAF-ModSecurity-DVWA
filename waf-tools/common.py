from pathlib import Path
import csv, json, subprocess, os
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
RESULTS = ROOT / 'results'
RESULTS.mkdir(exist_ok=True)

def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')

def docker(*args, timeout=30):
    p = subprocess.run(['docker','compose',*args], cwd=PROJECT, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
    if p.returncode:
        raise RuntimeError(p.stderr.strip()[:300] or 'Docker Compose command failed')
    return p.stdout, p.stderr

def mode():
    return docker('exec','-T','waf','printenv','MODSEC_RULE_ENGINE')[0].strip()

def save_json(path, value):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    os.replace(temp,path)

def read_csv(path):
    if not path.exists(): return []
    with path.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))

def write_csv(path, rows, fields):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
