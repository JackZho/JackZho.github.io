import unittest

from pickup import read, OUT
from report import alias_map
import json
from predict import Predictor


class ServiceChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data, _ = read()
        cls.data=data
        cls.predictor=Predictor()
        row = data[data['月'] == '2026-10'].iloc[0]
        cls.order = dict(品牌=row.品牌, 省=row.省, 市=row.市, 区=row.区,
                         addr=row.addr, t=str(row.t))

    def test_forecast(self):
        result = self.predictor.forecast(self.order)
        self.assertGreater(result['预计等待分钟'], 0)
        self.assertLessEqual(result['预计窗口'][0], result['预计上门时刻'])
        self.assertLessEqual(result['预计上门时刻'], result['预计窗口'][1])
        self.assertIn('主要贡献', result)

    def test_missing_field(self):
        with self.assertRaises(ValueError):
            self.predictor.forecast({'品牌': 'x'})

    def test_date_modes(self):
        for day,calibrated,future in [('2026-03-17',False,False),('2026-04-02',False,False),
                                      ('2026-06-01',True,False),('2027-01-01',True,True)]:
            result=self.predictor.forecast(dict(self.order,t=day+' 10:00'))
            self.assertEqual(result['已校准'],calibrated)
            self.assertEqual(result['外推'],future)
            self.assertEqual(result['模型快照'] is None,day.startswith('2026-03'))
        with self.assertRaises(ValueError):
            self.predictor.forecast(dict(self.order,t='2026-03-16 23:59'))

    def test_distant_extrapolation_stays_finite(self):
        # Exercise the supported input boundary, not a claim of forecasting reliability.
        v=[self.predictor.forecast(dict(self.order,t=day+' 10:10')) for day in ['2028-01-01','2261-12-31']]
        self.assertEqual(v[0]['预计等待分钟'],v[1]['预计等待分钟'])
        self.assertTrue(v[1]['外推'])

    def test_board_ids_and_replay(self):
        page=(OUT/'揽时.html').read_text(encoding='utf8')
        rows=json.JSONDecoder().raw_decode(page.split('const data=',1)[1])[0]
        archive=json.JSONDecoder().raw_decode(page.split('const archive=',1)[1])[0]
        self.assertEqual(len(archive),len(self.data))
        aliases=alias_map(self.data)
        test=self.data[self.data.月>='2026-08']
        for i in (0,511,1020):
            row=test.iloc[i]
            shown=rows[i]
            self.assertEqual(shown['地址'],aliases['key'][row.key])
            payload=dict(品牌编号=shown['品牌'],区域编号=shown['区'],地址编号=shown['地址'],t=str(row.t))
            result=self.predictor.forecast(payload)
            self.assertAlmostEqual(result['预计等待分钟'],shown['下单'],delta=.051)
            with self.assertRaises(ValueError):
                self.predictor.forecast(dict(payload,区域编号='R999'))


if __name__ == '__main__':
    unittest.main()
