"""Synthetic records only. No personal fields or source examples in fixtures."""
import unittest
import pandas as pd
from pickup import SOURCE, preprocess

def source(*variants):
    base=dict(zip(SOURCE,['甲','甲省','甲市','甲区','青禾路 ８号＊＊','C1','S1',
                          '2026-04-01 23:55','2026-04-02 00:10','分点**']))
    return pd.DataFrame([{**base,**r} for r in variants],columns=SOURCE)

class PreprocessTests(unittest.TestCase):
    def test_exclusive_reasons(self):
        rows=source({}, {}, {'取件时间':'不明','寄件地址（脱敏）':''},
                    {'下单时间':123}, {'取件时间':'2026-04-01 23:55'},
                    {'取件时间':'2026-03-31'}, {'区':'　'},
                    *[{'寄件地址（脱敏）':addr} for addr in ['****','？ ？','未知','＊＊乱码','�路','A**']])
        d,a=preprocess(rows)
        self.assertEqual([a[k] for k in ('去重删除','无法解析','非正等待','缺核心字段','地址占位','地址异常','保留')],
                         [1,2,2,1,2,3,2])
        self.assertEqual(d.y.tolist(),[15,15])
        self.assertEqual(set(d.质量),{'常规','低信息'})
        self.assertEqual(d.loc[d.质量=='常规',['addr','可见长度','遮盖数','门牌提示']].values.tolist(),
                         [['青禾路8号**',5,2,1]])
        self.assertEqual(len(preprocess(rows,False)[0]),3)

    def test_conflict_is_not_identity(self):
        d,a=preprocess(source({}, {'快递品牌':'乙','省':'乙省','网点地址（脱敏）':'分点二**'},
                              {'市':'乙市'}))
        self.assertEqual(d.key.nunique(),3)
        for col in ['跨省市名','跨市区名','跨品牌网点','跨品牌人员','多地址网点']:
            self.assertEqual(a[col],1)
        self.assertEqual(a['保留'],3)

    def test_invalid_only_and_schema(self):
        rows=source({'寄件地址（脱敏）':None})
        self.assertTrue(preprocess(rows)[0].empty)
        with self.assertRaises(ValueError):
            preprocess(rows[rows.columns[::-1]])

class ReferenceTests(unittest.TestCase):
    def test_group_excludes_midnight_and_future(self):
        from portable import reference_counts
        h=pd.DataFrame(dict(key=['A','B','A','A'],区=['甲']*4,品牌=['甲']*4,
                            end=pd.to_datetime(['2026-08-01 12:00','2026-08-01 23:59',
                                               '2026-08-02 00:00','2026-08-03 11:00']),
                            y=[20,40,500,700]))
        b=pd.DataFrame(dict(key=['A','C'],区=['甲','乙'],品牌=['甲','乙'],
                            t=pd.to_datetime(['2026-08-03 12:00']*2),历史同址=[1,0]))
        ref=reference_counts(h,b)
        self.assertEqual(ref.同区同品牌组数.tolist(),[2,0])
        self.assertEqual(ref.同区同品牌原始中位.iloc[0],30)
        self.assertTrue(pd.isna(ref.同址原始中位.iloc[1]))
        self.assertEqual(ref.同址原始中位.iloc[0],20)
