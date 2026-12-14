from pathlib import Path
import sys,json
from flask import Flask,render_template
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from common import RESULTS, read_csv
app=Flask(__name__)
@app.get('/')
def index():
    try: data=json.loads((RESULTS/'snapshot.json').read_text(encoding='utf-8'))
    except (OSError,ValueError): data=None
    latest={}
    for r in read_csv(RESULTS/'benchmark_summary.csv'): latest[r['mode']]=r
    return render_template('index.html',data=data,bench=[latest[m] for m in ('Off','DetectionOnly','On') if m in latest],security=read_csv(RESULTS/'security_summary.csv'))
@app.after_request
def headers(response):
    response.headers['Cache-Control']='no-store'; response.headers['X-Content-Type-Options']='nosniff'; response.headers['Content-Security-Policy']="default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'"; return response
if __name__=='__main__': app.run(host='127.0.0.1',port=5000,debug=False)
