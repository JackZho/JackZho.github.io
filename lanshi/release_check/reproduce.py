"""Run the local competition workflow using the active interpreter. No downloads."""
import argparse
import importlib.util
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent

def execute(*args):
    print('>>>',*args,flush=True)
    subprocess.run([sys.executable,'-X','utf8',*args],cwd=ROOT,check=True)

if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--strict',action='store_true',help='Retrain without each individual address. Takes substantially longer.')
    arg.add_argument('--paper',action='store_true',help='Render the figures and Word manuscript for the competition workbook.')
    arg.add_argument('--edge',action='store_true',help='Run the offline browser checks and the address/brand matrix.')
    opts=arg.parse_args()
    if not Path(os.getenv('LANSHI_WORKBOOK',ROOT/'快递上门揽件数据集.xlsx')).is_file():
        raise SystemExit('请先提供赛事授权工作簿，详见 README.md。')
    if opts.paper and not importlib.util.find_spec('docx'):
        raise SystemExit('生成论文需要 python-docx，请先安装 requirements-review.txt。')
    if opts.edge and not importlib.util.find_spec('playwright'):
        raise SystemExit('浏览器验收需要 playwright 和本机 Edge，详见 README.md。')
    if opts.strict:execute('address_holdout.py')
    execute('pickup.py')
    execute('validate_mix.py')
    execute('-m','unittest','discover','-v')
    if opts.paper:
        execute('paper_plot.py')
        execute('paper.py')
    if opts.edge:
        execute('check_static.py')
        execute('check_matrix.py')
    print('已完成所选步骤。',flush=True)
