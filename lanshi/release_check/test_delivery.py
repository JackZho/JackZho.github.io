"""Verify the shipped file, including its embedded records and aggregate experiments."""
import unittest
import json
import re
from pickup import ROOT, OUT, read

class DeliveryChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html=(ROOT/'揽时.html').read_text(encoding='utf8')
        def get(key):
            return json.JSONDecoder().raw_decode(cls.html.split(key+'=',1)[1])[0]
        cls.rows=get('const data')
        cls.archive=get('const archive')
        cls.bench=get('bench')
        cls.transfer=get('const transfer')
        cls.experiment=get('const experiment')

    def test_no_raw_fields(self):
        source,_=read()
        for col in ['addr','office','rider','site','品牌','省','市','区']:
            # A mask without a visible character can also occur in synthetic examples.
            matches=sum(v in self.html for v in set(source[col]) if v.strip('*'))
            self.assertEqual(matches,0,col)
        for r in self.archive:
            self.assertEqual(set(r),{'区','品牌','地址','网点','下单','揽件','耗时'})
        for r in self.rows+self.archive:
            for k,c in [('地址','A'),('区','R'),('品牌','B'),('网点','S')]:
                self.assertRegex(r[k],'^'+c+'[0-9]{3,4}$')

    def test_static(self):
        self.assertEqual(self.html,(OUT/'揽时.html').read_text(encoding='utf8'))
        self.assertIn("connect-src 'none'",self.html)
        self.assertFalse(re.search(r'(?:src|href)\s*=\s*["\x27](?!data:|#)|\bfetch\s*\(|XMLHttpRequest|localStorage|sendBeacon',self.html,re.I))
        for token in ['__ENGINE__','__DATA__','__APP__','__STYLE__','__BOOT__']:
            self.assertNotIn(token,self.html)

    def test_population(self):
        counts=[sum(lo<=r['网点近周量']<hi for r in self.rows)
                for lo,hi in [(0,1),(1,5),(5,9),(9,99999)]]
        self.assertEqual(counts,[r['rows'] for r in self.bench['capacity']['strategies']])
        site=next(r for r in self.transfer if r['dim']=='网点' and r['code']=='合计')
        self.assertEqual(site['n'],len(self.rows))
        self.assertEqual(site['groups'],len(set(r['网点'] for r in self.rows)))
        self.assertTrue(all(r['n']>=30 for r in self.transfer if r['dim']=='网点'))
        for k in ['区','品牌']:
            folds=[r for r in self.transfer if r['dim']==k and r['code']!='合计']
            self.assertEqual({r['code'] for r in folds},{r[k] for r in self.rows})
            self.assertEqual(sum(r['n'] for r in folds),len(self.rows))
            overall=next(r for r in self.transfer if r['dim']==k and r['code']=='合计')
            for metric in ['mae','coverage','base','width']:
                self.assertAlmostEqual(overall[metric],sum(r[metric]*r['n'] for r in folds)/len(self.rows))

    def test_experimental_intervals(self):
        r=self.experiment['laterWindows']['分侧校准']
        for key,metric in [('超时','late'),('区间内','hit')]:
            self.assertEqual(sum(row['分侧判定']==key for row in self.rows),round(r['n']*r[metric]))
        self.assertAlmostEqual(r['mae'],sum(abs(row['下单']-row['y']) for row in self.rows)/len(self.rows),places=5)
        experiment=self.experiment['boundary']
        self.assertEqual(experiment['later']['0']['n'],len(self.rows))
        self.assertLess(experiment['development'][str(experiment['selected'])]['jumps'],
                        experiment['development']['0']['jumps']/2)
        if 'strict' in self.experiment:
            result=self.experiment['strict']
            self.assertEqual(result['total']['addresses'],len(set(r['地址'] for r in self.rows)))
            for key in ['by_status','by_month']:
                self.assertEqual(sum(g['rows'] for g in result[key].values()),len(self.rows))
                self.assertAlmostEqual(sum(g['rows']*g['excluded'] for g in result[key].values())/len(self.rows),result['total']['excluded'])
