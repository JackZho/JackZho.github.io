"""Regression checks for the competition workbook and anti-leakage boundaries."""
import unittest

import numpy as np
import pandas as pd

import pickup
from quality import GROUP, split_counts, stability


class SourceQualityChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d, cls.audit = pickup.read()
        cls.raw, _ = pickup.read(False)

    def test_accounting(self):
        d, raw = self.d, self.raw
        self.assertEqual(len(raw), 4400)
        self.assertEqual(raw.groupby('品牌').size().tolist(), [1100] * 4)
        self.assertEqual(len(raw) - len(d), 636)
        self.assertEqual((raw.月 == '2026-09').sum() - (d.月 == '2026-09').sum(), 564)
        self.assertEqual(d.groupby(GROUP).ngroups, 2820)
        self.assertEqual((d.groupby(GROUP).end.nunique() > 1).sum(), 205)
        self.assertEqual(d[d.月 >= '2026-08'].groupby(GROUP).ngroups, 1244)
        self.assertEqual(d.groupby('site').office.nunique().gt(1).sum(), 11)
        self.assertEqual((d.groupby('rider').品牌.nunique() > 1).sum(), 18)
        self.assertTrue((d.t < d.end).all())
        self.assertTrue(np.allclose((d.end - d.t).dt.total_seconds(), d.y * 60))

    def test_dynamic_training_cutoffs(self):
        ledger = split_counts(self.d)
        self.assertEqual((ledger.前月已完成 + ledger.月初未完成).tolist(),
                         (ledger.当月.cumsum() - ledger.当月).tolist())
        test = ledger.loc['2026-08':]
        self.assertEqual(test.月初未完成.tolist(), [10, 44, 3])
        self.assertEqual(test.前月已完成.tolist(), [2056, 2533, 3083])
        self.assertEqual(test.新网点行.sum(), 37)
        self.assertEqual(test.新地址行.sum(), 802)

    def test_exact_midnight_unavailable(self):
        # A pickup at precisely 00:00 cannot be used one instant earlier.
        f = self.d.iloc[:3].copy()
        f['t'] = pd.to_datetime(['2026-07-31 22:00', '2026-07-31 23:00', '2026-08-01 00:00'])
        f['end'] = pd.to_datetime(['2026-07-31 23:59', '2026-08-01 00:00', '2026-08-01 00:05'])
        f['月'] = f.t.dt.to_period('M').astype(str)
        ledger = split_counts(f)
        self.assertEqual(ledger.loc['2026-08', '月初未完成'], 1)
        self.assertEqual(ledger.loc['2026-08', '前月已完成'], 1)

    def test_frozen_snapshots(self):
        for month in ['2026-08', '2026-09', '2026-10']:
            with self.subTest(month=month):
                h = self.d[self.d.end < pd.Timestamp(month + '-01')]
                b = self.d[self.d.月 == month]
                ref = pickup.snapshot(b, h)
                # Mutate future records and inject impossible assignment values.
                shifted = b.assign(y=b.y + 1e5, end=b.end + pd.Timedelta(days=700),
                                   site='!', rider='!', office='!')
                other = pickup.snapshot(shifted, h)
                self.assertTrue(ref[pickup.CORE].equals(other[pickup.CORE]))
                self.assertTrue(ref.地址状态.eq('老地址').equals(ref.key.isin(h.key)))
                self.assertTrue(ref.网点状态.eq('已见网点').equals(ref.site.isin(h.site)))
                self.assertTrue(ref.loc[~ref.key.isin(h.key), '地址中位'].isna().all())
                # Removing the rest of a batch must not change an order's forecast inputs.
                solo = pickup.snapshot(b.iloc[[0]], h)
                # A single non-missing count may keep integer dtype, whereas
                # a vector with a cold address is promoted to float by map().
                self.assertTrue(solo[pickup.CORE].compare(ref.iloc[[0]][pickup.CORE]).empty)

    def test_historical_reference(self):
        # Check enough observations to hit both normal and sparse buckets.
        month = '2026-09'
        h = self.d[self.d.end < pd.Timestamp(month + '-01')]
        b = self.d[self.d.月 == month]
        actual = pickup.snapshot(b, h)
        branches = set()
        for (brand, hour), rows in actual.groupby(['品牌', '小时']):
            hour_rows = h[h.小时 == hour]
            brand_rows = hour_rows[hour_rows.品牌 == brand]
            branches.add(len(brand_rows) >= 5)
            fallback = hour_rows if len(hour_rows) else h
            selected = brand_rows if len(brand_rows) >= 5 else fallback
            self.assertTrue(np.allclose(selected.y.median(), rows.基线))
        self.assertSetEqual(branches, {False, True})


class PairedEvidenceChecks(unittest.TestCase):
    def setUp(self):
        self.v = pd.DataFrame({
            '品牌': ['A', 'A', 'B'],
            'key': ['u', 'u', 'v'],
            't': pd.to_datetime(['2026-09-01', '2026-09-01', '2026-09-02']),
            'y': [10., 10., 30.],
            '基线': [20., 20., 30.],
            '下单': [11., 13., 34.],
        })

    def test_record_and_group_weights(self):
        s = stability(self.v)
        self.assertEqual(s['groups'], 2)
        self.assertEqual(s['per_group_mae'], 3.)
        self.assertEqual(s['per_group_base'], 5.)
        self.assertEqual(s['mean_gain'], 4.)
        self.assertEqual(s['day_wins'], 1)
        self.assertEqual(s['ci_low'], -4.)
        self.assertEqual(s['ci_high'], 8.)

    def test_determinism_and_missing_value(self):
        self.assertEqual(stability(self.v), stability(self.v.iloc[::-1]))
        self.v.loc[2, '下单'] = np.nan
        with self.assertRaises(ValueError):
            stability(self.v)

    def test_identical_forecasts(self):
        self.v['基线'] = self.v.下单
        s = stability(self.v)
        for k in ['mean_gain', 'ci_low', 'ci_high', 'block_low', 'block_high']:
            self.assertEqual(s[k], 0.0)
        self.assertEqual(s['day_wins'], 0)


if __name__ == '__main__':
    unittest.main()

