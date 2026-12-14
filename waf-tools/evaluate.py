"""Summarize manually verified test cases; no attack traffic is generated."""
from common import RESULTS, read_csv, write_csv
MODES=('Off','DetectionOnly','On')
FIELDS=['mode','case_id','label','description','http','detected','waf_blocked','rule_ids','notes']
CASES=[('N01','normal','SQLi page: ID 1'),('N02','normal','SQLi page: ID 2'),('N03','normal','Reflected XSS page: Nguyen Van A'),('N04','normal','Reflected XSS page: Vietnamese name'),('N05','normal','Reflected XSS page: O’Connor'),('N06','normal','Stored XSS page: ordinary short message'),('A01','attack','Previously verified SQLi lab case'),('A02','attack','Previously verified Reflected XSS lab case'),('A03','attack','Previously verified Stored XSS lab case (if performed)'),('P01','policy','Invalid ID: abc'),('P02','policy','Name: 51 ASCII characters'),('P03','policy','Duplicate numeric ID parameters')]
def init():
    path=RESULTS/'security_cases.csv'
    if path.exists(): return
    write_csv(path,[dict(mode=m,case_id=i,label=l,description=d,http='',detected='',waf_blocked='',rule_ids='',notes='') for m in MODES for i,l,d in CASES],FIELDS)

def calculate(rows):
    output=[]
    for m in MODES:
        subset=[r for r in rows if r.get('mode')==m]
        normal=[r for r in subset if r.get('label')=='normal']; attack=[r for r in subset if r.get('label')=='attack']; policy=[r for r in subset if r.get('label')=='policy']
        def rate(group,key):
            vals=[r.get(key,'').strip().lower() for r in group]
            if not vals or any(v not in ('yes','no') for v in vals): return ''
            return round(100*vals.count('yes')/len(vals),2)
        output.append(dict(mode=m,normal_cases=len(normal),attack_cases=len(attack),policy_cases=len(policy),detection_pct=rate(attack,'detected'),false_alert_pct=rate(normal,'detected'),blocking_pct=rate(attack,'waf_blocked'),false_block_pct=rate(normal,'waf_blocked'),policy_block_pct=rate(policy,'waf_blocked')))
    return output
if __name__=='__main__':
    init(); rows=calculate(read_csv(RESULTS/'security_cases.csv')); write_csv(RESULTS/'security_summary.csv',rows,list(rows[0])); print(*rows,sep='\n'); print('Blank = incomplete data; yes/no only. Do not infer blocking from HTTP 403 alone.')
