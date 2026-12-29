from pathlib import Path
def read(name):return Path(name).read_text(encoding='utf8')
def save(name,s):Path(name).write_text(s,encoding='utf8')
s=read('paper.py').replace('两种加权方式分别反映每笔寄件和每个地址的平均变化。','按行计的变化更大，表明高频地址对整体改善贡献较多。对每个地址均承诺相同幅度的改善缺少依据。')
s=s.replace('验证。各端点','验证。各端点')
save('paper.py',s)
s=read('local.js').replace('本实验仍可使用同一地区的其他地址，因而检验的是同址依赖程度。','按行变化大于按地址等权的变化，高频寄件地址对整体改善贡献较多。实验仍可使用同区其他地址。')
save('local.js',s)
s=read('slides.py').replace("    slide('分层诊断'", """    holdout=ROOT/'private'/'address_holdout.json'
    if holdout.is_file():
        strict=json.loads(holdout.read_text(encoding='utf8'))
        slide('地址价值', '重复寄件较多的地址贡献了更多误差改善',
              f'''{_table(['原分组','记录','常规 MAE','移除同址历史','差值 / 分钟'],[
              [k,r['rows'],_num(r['standard'],2),_num(r['excluded'],2),_num(r['delta'],2)]
              for k,r in [('全部',strict['total']),*strict['by_status'].items()]])}
<p class="read">对 {strict['total']['addresses']} 个地址逐一重新训练。按订单平均，移除同址历史后误差增加 {strict['total']['delta']:.2f} 分钟。按地址等权，增加 {strict['equal_key_delta']:.2f} 分钟。</p>''',
              '每个地址的所有订单均从对应轮次的训练、校准和相似检索中排除。')
    slide('分层诊断'""")
save('slides.py',s)
