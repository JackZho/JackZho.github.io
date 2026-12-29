import unittest
import json
import re
from pathlib import Path
from pickup import read, snapshot, CORE, OUT, pd

class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d,cls.audit=read()
        page=(OUT/'揽时.html').read_text(encoding='utf8')
        cls.v=pd.DataFrame(json.JSONDecoder().raw_decode(page.split('const data=',1)[1])[0])

    def test_counts(self):
        self.assertEqual(self.audit['重复'],636)
        self.assertEqual(len(self.d),3764)
        self.assertEqual(len(self.v),1698)
        self.assertTrue((self.d.y>0).all())

    def test_no_leakage(self):
        d=self.d
        start=pd.Timestamp('2026-10-01')
        h=d[d.end<start]
        b=d[d.t>=start]
        original=snapshot(b,h)
        changed=snapshot(b.assign(end=start,y=99999,rider='x',site='x'),h)
        pd.testing.assert_frame_equal(original[CORE],changed[CORE])
        self.assertFalse(set(original[original.地址状态=='新地址'].key)&set(h.key))

    def test_export(self):
        v=self.v
        self.assertFalse({'addr','site','office','rider','key','end'}&set(v))
        self.assertTrue(v.地址.str.fullmatch('A[0-9]+').all())
        self.assertTrue(v.网点.str.fullmatch('S[0-9]+').all())
        self.assertTrue(v.下单.between(v.lo,v.hi).all())
        self.assertEqual(v.y.between(v.lo,v.hi).sum(),1396)
        self.assertAlmostEqual(v[v.月=='2026-10'].iloc[0].下单,544.4,places=1)
        self.assertAlmostEqual((v.y-v.下单).abs().mean(),168.56,places=2)
        for _,g in v.groupby('月'):
            self.assertLess((g.y-g.下单).abs().mean(),(g.y-g.基线).abs().mean())

    def test_history_pool(self):
        from modeling import local_history
        d=self.d
        x=d[d.月=='2026-10'].iloc[:4]
        before=d[d.end < x.t.min().normalize()-pd.Timedelta(days=1)]
        ref=local_history(before,x)
        # Repeating completed events and appending unseen future labels must not change results.
        extra=pd.concat([before,before,d[d.月=='2026-10']])
        pd.testing.assert_frame_equal(ref,local_history(extra,x))

    def test_adaptive_history(self):
        from modeling import local_history
        x=self.d.iloc[[0]].copy()
        x['t']=pd.Timestamp('2026-10-10 12:00')
        x['分钟']=720
        for wait,expected in [(60,67.5),(480,540),(1600,1660)]:
            h=x.assign(t=pd.Timestamp('2026-10-01 13:00'),分钟=780,y=wait)
            h['end']=h.t+pd.Timedelta(minutes=wait)
            got=local_history(h,x.drop(columns=['end','y']))
            self.assertAlmostEqual(got.相似中位.iloc[0],expected)

    def test_regional_cutoff_and_rapid_history(self):
        from modeling import local_history
        x=self.d.iloc[[0]].copy()
        x['t']=pd.Timestamp('2026-10-10 17:00')
        x['分钟']=1020
        h=pd.concat([x]*5,ignore_index=True)
        h['t']=pd.date_range('2026-10-01 17:00',periods=5)
        h['y']=[20,30,800,850,900]
        h['end']=h.t+pd.to_timedelta(h.y,unit='m')
        query=x.drop(columns=['end','y'])
        def eta(history,rapid=True):
            return local_history(history,query,rapid=rapid).相似中位.iloc[0]
        self.assertLess(eta(h),eta(h,False))
        # A new fast pickup completed after the cutoff cannot trigger the rule.
        h.loc[1,'end']=pd.Timestamp('2026-10-09')
        h.loc[1,'t']=h.loc[1,'end']-pd.Timedelta(minutes=30)
        h.loc[1,'分钟']=1410
        self.assertEqual(eta(h),eta(h.iloc[[0,2,3,4]]))
        self.assertEqual(eta(h),eta(h,False))

    def test_nav_icons(self):
        source=(Path(__file__).resolve().parent/'workbench.js').read_text(encoding='utf8')
        names=re.search(r'const pages=\{([^}]+)\}',source).group(1)
        icons=re.search(r'const icons=\{([^}]+)\}',source).group(1)
        for key in re.findall(r'(\w+):',names):
            self.assertIn(f'{key}:',icons)


