"""Low-rate sequential benchmark of the local DVWA login page, never external hosts."""
import argparse, math, statistics, threading, time, urllib.request, urllib.error, subprocess
from common import docker, mode, now, RESULTS, read_csv, write_csv
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
def request(url):
    start=time.perf_counter()
    try:
        with opener.open(url,timeout=5) as r: r.read(); status=r.status
    except urllib.error.HTTPError as e: status=e.code; e.close()
    except (OSError,urllib.error.URLError): status=0
    return status,(time.perf_counter()-start)*1000

def stats(stop, rows):
    while not stop.is_set():
        try:
            cid=docker('ps','-q','waf')[0].strip()
            if not cid: return
            p=subprocess.run(['docker','stats','--no-stream','--format','{{.CPUPerc}}|{{.MemUsage}}|{{.MemPerc}}',cid],capture_output=True,text=True,timeout=10)
            if p.returncode==0:
                cpu,mem,percent=p.stdout.strip().split('|'); rows.append((cpu,mem,percent))
        except (OSError,RuntimeError,ValueError,subprocess.TimeoutExpired): pass
        stop.wait(1)

def run(n, expected):
    current=mode()
    if current!=expected: raise SystemExit(f'Expected {expected}, container reports {current}. Update compose first.')
    address = docker('port', 'waf', '8080')[0].strip()
    host, separator, port = address.rpartition(':')
    if host != '127.0.0.1' or not separator or not port.isdecimal():
        raise SystemExit('Expected WAF port published on 127.0.0.1.')
    url = f'http://127.0.0.1:{port}/login.php'
    for _ in range(3):
        status,_=request(url)
        if status!=200: raise SystemExit(f'Warmup returned {status}, expected 200. Check local DVWA login page.')
    stamp=now(); samples=[]; resource=[]; stop=threading.Event(); worker=threading.Thread(target=stats,args=(stop,resource),daemon=True); worker.start()
    start=time.perf_counter()
    try:
        for i in range(n):
            status,ms=request(url); samples.append(dict(run=stamp,mode=current,index=i+1,http=status,ms=round(ms,3))); time.sleep(.2)
    finally: stop.set(); worker.join(12)
    elapsed=time.perf_counter()-start
    good=[r['ms'] for r in samples if r['http']==200]; good.sort()
    def avg_cpu():
        return round(statistics.mean(float(x[0].rstrip('%')) for x in resource),3) if resource else ''
    summary=dict(run=stamp,mode=current,requests=n,ok=len(good),errors=n-len(good),mean_ms=round(statistics.mean(good),3) if good else '',median_ms=round(statistics.median(good),3) if good else '',p95_ms=good[math.ceil(.95*len(good))-1] if good else '',cpu_mean_pct=avg_cpu(),memory_last=resource[-1][1] if resource else '',resource_samples=len(resource))
    for name,rows in [('benchmark_samples.csv',samples),('benchmark_summary.csv',[summary])]:
        path=RESULTS/name; write_csv(path,read_csv(path)+rows,list(rows[0]))
    if resource:
        rows=[dict(run=stamp,mode=current,cpu=x[0],memory=x[1],memory_pct=x[2]) for x in resource]
        path=RESULTS/'benchmark_resources.csv'; write_csv(path,read_csv(path)+rows,list(rows[0]))
    print(summary)
    if len(good)!=n: print('WARNING: errors present; do not compare this run as a clean benchmark.')

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--mode',required=True,choices=['Off','DetectionOnly','On']); p.add_argument('--requests',type=int,default=30,choices=range(10,101),metavar='10..100'); a=p.parse_args(); run(a.requests,a.mode)
