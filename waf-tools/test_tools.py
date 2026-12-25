import unittest,json
from collect import parse
from evaluate import calculate
class Tests(unittest.TestCase):
    def test_parse(self):
        base={'unique_id':'a','time_stamp':'Thu Dec 3 14:44:58 2026','is_interrupted':True,'request':{'uri':'/vulnerabilities/sqli/?private=secret','headers':{'Cookie':'secret'}},'response':{'http_code':403,'body':'secret'},'producer':{'secrules_engine':'Enabled'},'messages':[{'details':{'ruleId':'942100'},'message':'SQLi'},{'details':{'ruleId':'949110'},'message':'Inbound Anomaly Score Exceeded (Total Score: 5)'}]}
        line=json.dumps({'transaction':base})
        data=parse([line,line,'172.19.0.1 - - [03/Dec/2026:14:44:58 +0000] "GET / HTTP/1.1" 403 120 "-" "agent"'])
        self.assertEqual(data['access_total'],1); self.assertEqual(data['audit_total'],1); self.assertEqual(data['waf_blocked'],1); self.assertEqual(data['events'][0]['score'],5); self.assertEqual(data['events'][0]['mode'],'On'); self.assertNotIn('secret',json.dumps(data))
        base['is_interrupted']=False; self.assertEqual(parse([json.dumps({'transaction':base})])['waf_blocked'],0)
    def test_evaluate(self):
        r=calculate([{'mode':'On','label':'attack','detected':'yes','waf_blocked':'yes'},{'mode':'On','label':'normal','detected':'no','waf_blocked':'no'}])[-1]
        self.assertEqual(r['detection_pct'],100); self.assertEqual(r['false_block_pct'],0); self.assertEqual(r['policy_block_pct'],'')
if __name__=='__main__': unittest.main()
