"""Read-only collector: retain safe metadata, never raw HTTP bodies, cookies or query strings."""
import argparse, json, re, time, subprocess
from collections import Counter
from common import docker, now, save_json, RESULTS

ACCESS = re.compile(r'\[[^\]]+\]\s+"[A-Z]+\s+[^\s"]+\s+HTTP/[0-9.]+"\s+(\d{3})\s')
SCORE = re.compile(r'Inbound Anomaly Score Exceeded\s*\(Total Score:\s*(\d+)\)',re.I)
SAFE_PATH = re.compile(r'^/[A-Za-z0-9_./-]{0,160}$')
SAFE_TIME = re.compile(r'^[A-Za-z0-9 :+.,TZ-]{1,80}$')

def parse(lines):
    events, access, seen = [], Counter(), set()
    for line in lines:
        s=line.strip()
        # Compose --no-log-prefix normally returns raw JSON, sometimes prefixed by daemon text.
        start=s.find('{"transaction"')
        if start<0 and s.startswith('{'): start=0
        if start>=0:
            try: t=json.loads(s[start:]).get('transaction')
            except (ValueError,AttributeError): continue
            if not isinstance(t,dict): continue
            uid=str(t.get('unique_id',''))
            if uid and uid in seen: continue
            if uid: seen.add(uid)
            req=t.get('request') or {}; response=t.get('response') or {}; producer=t.get('producer') or {}
            ids=set(); score=None
            for m in t.get('messages') or []:
                if not isinstance(m,dict): continue
                rid=str((m.get('details') or {}).get('ruleId',''))
                if re.fullmatch(r'\d{1,10}',rid): ids.add(rid)
                match=SCORE.search(str(m.get('message','')))
                if match: score=int(match.group(1))
            kinds=[]
            if any(x.startswith('942') for x in ids): kinds.append('SQLi')
            if any(x.startswith('941') for x in ids): kinds.append('XSS')
            if any(x in {'10001','10002','10003','10004','10005'} for x in ids): kinds.append('Custom')
            if ids and not kinds: kinds.append('Other')
            status=response.get('http_code')
            try: status=int(status)
            except (TypeError,ValueError): status=None
            interrupted=t.get('is_interrupted')
            interrupted=interrupted is True or str(interrupted).lower()=='true'
            engine=producer.get('secrules_engine','Unknown')
            # libmodsecurity reports SecRuleEngine On as "Enabled" in the audit log.
            engine={'Enabled':'On','Disabled':'Off'}.get(engine,engine)
            if engine not in ('On','Off','DetectionOnly'): engine='Unknown'
            # A 403 alone is NOT proof of WAF blocking.
            outcome='Blocked' if interrupted and status==403 else ('Interrupted' if interrupted else ('Alert' if ids else 'Audit'))
            path=str(req.get('uri','')).split('?',1)[0]
            stamp=str(t.get('time_stamp',''))
            events.append(dict(time=stamp if SAFE_TIME.fullmatch(stamp) else '', path=path if SAFE_PATH.fullmatch(path) else '(hidden)',mode=engine,status=status,rule_ids=sorted(ids),types=kinds,score=score,outcome=outcome))
            continue
        m=ACCESS.search(s)
        if m: access[m.group(1)]+=1
    return dict(access_total=sum(access.values()),access_403=access['403'],access_status=dict(access),audit_total=len(events),waf_blocked=sum(e['outcome']=='Blocked' for e in events),alerts=sum(bool(e['rule_ids']) for e in events),types={k:sum(k in e['types'] for e in events) for k in ('SQLi','XSS','Custom','Other')},events=events[-200:][::-1])

def collect(minutes):
    out,err=docker('logs','--no-color','--no-log-prefix',f'--since={minutes}m','waf',timeout=60)
    data=parse((out+'\n'+err).splitlines()); data.update(updated=now(),window_minutes=minutes)
    save_json(RESULTS/'snapshot.json',data)
    print(f"{data['updated']} | access={data['access_total']} audit={data['audit_total']} blocked={data['waf_blocked']}",flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--minutes',type=int,default=30,choices=range(1,121),metavar='1..120'); p.add_argument('--watch',action='store_true'); a=p.parse_args()
    try:
        while True:
            try: collect(a.minutes)
            except (RuntimeError,OSError,TimeoutError,subprocess.TimeoutExpired) as e:
                print('Collector error:',str(e)[:300],flush=True)
                if not a.watch: raise SystemExit(1)
            if not a.watch: break
            time.sleep(5)
    except KeyboardInterrupt: pass
