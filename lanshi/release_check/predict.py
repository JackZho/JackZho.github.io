"""Loopback-only, date-aware pickup scoring. No order logging."""
import argparse
import json
import re
import unicodedata
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import unquote, urlsplit
import pandas as pd

from modeling import Monthly, enrich
from pickup import read, OUT
from report import alias_map

REQUIRED = ['品牌','省','市','区','addr','t']

def clean(value):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC',str(value or '')))

class Predictor:
    def __init__(self):
        self.d,_=read()
        self.lookup={k:{code:value for value,code in vals.items()} for k,vals in alias_map(self.d).items()}
        self.first=self.d.end.min().normalize()+pd.Timedelta(days=2)
        self.last=self.d.end.max()
        self.models={}
        self.lock=Lock()
        self.rich=None

    def inputs(self, order):
        if not isinstance(order,dict):
            raise ValueError('请提交订单对象')
        if '品牌编号' in order:
            brand=self.lookup['品牌'].get(order['品牌编号'])
            district=self.lookup['区'].get(order.get('区域编号'))
            if not brand or not district:
                raise ValueError('请选择有效品牌和区域')
            key=self.lookup['key'].get(order.get('地址编号'))
            if order.get('地址编号') and (not key or key.split('|',3)[2]!=district):
                raise ValueError('地址编号与区域不匹配')
            return brand,district,key or ''
        missing=[k for k in REQUIRED if not clean(order.get(k))]
        if missing:
            raise ValueError('缺少字段：'+'、'.join(missing))
        brand,province,city,district,addr=[clean(order[k]) for k in REQUIRED[:-1]]
        return brand,district,'|'.join((province,city,district,addr))

    def forecast(self,order):
        brand,district,key=self.inputs(order)
        if not isinstance(order.get('t'),str):
            raise ValueError('请指定下单时间')
        t=pd.to_datetime(order['t'],errors='coerce')
        if pd.isna(t) or t.tzinfo is not None or t.year>2261:
            raise ValueError('请提供有效的本地下单日期和时间')
        if t<self.first:
            raise ValueError(f'历史样本不足，最早支持 {self.first:%Y-%m-%d}')
        start=t.to_period('M').start_time
        cutoff=t.normalize()-pd.Timedelta(days=1)
        # Once all observations have completed, future months share one frozen model.
        snapshot=min(start,(self.last.to_period('M')+1).start_time)
        batch=pd.DataFrame([dict(t=t,品牌=brand,区=district,key=key)])
        with self.lock:
            b=enrich(self.d,batch)
            if snapshot not in self.models:
                if self.rich is None:
                    self.rich=enrich(self.d,self.d)
                train=self.rich[self.rich.end<snapshot].dropna(subset=['相似中位'])
                self.models[snapshot]=Monthly(train) if len(train)>1 else None
            model=self.models[snapshot]
            r=model.predict(b).iloc[0] if model else b.iloc[0]
        calibrated=model is not None and start>=pd.Timestamp('2026-06-01')
        point=r.下单 if model else r.相似中位
        lo,hi=(r.lo,r.hi) if calibrated else (min(point,r.相似下分位),max(point,r.相似上分位))
        def stamp(minutes):
            return (t+pd.Timedelta(minutes=float(minutes))).strftime('%Y-%m-%d %H:%M')
        return {'下单时刻':stamp(0),'预计等待分钟':round(float(point),1),'预计上门时刻':stamp(point),
                '预计窗口':[stamp(lo),stamp(hi)],'历史同址样本':int(r.历史同址),
                '相似中位分钟':round(float(r.相似中位),1),'主要贡献':r.贡献 if model else '月初训练历史不足，仅参考相似订单',
                '模型':'相似历史 + CatBoost' if model else '相似历史 · 冷启动',
                '已校准':calibrated,'模型快照':snapshot.strftime('%Y-%m') if model else None,
                '历史截止':cutoff.strftime('%Y-%m-%d'),'历史样本':int((self.d.end<cutoff).sum()),
                '数据截至':self.last.strftime('%Y-%m-%d'),'外推':bool(t>self.last)}

class Handler(BaseHTTPRequestHandler):
    predictor=None

    def reply(self,status,payload):
        page=isinstance(payload,bytes)
        body=payload if page else json.dumps(payload,ensure_ascii=False,allow_nan=False).encode()
        self.send_response(status)
        self.send_header('Content-Type',('text/html' if page else 'application/json')+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        hosts={f'{host}:{self.server.server_port}' for host in ('localhost','127.0.0.1')}
        host=self.headers.get('Host')
        if host not in hosts or self.headers.get('Origin','http://'+host)!='http://'+host:
            self.reply(403,{'error':'仅限本机同源调用'})
            return False
        return True

    def do_GET(self):
        if not self.allowed():return
        path=unquote(urlsplit(self.path).path)
        if path=='/health':
            self.reply(200,{'ok':True,'first':str(self.predictor.first.date()),'last':str(self.predictor.last.date())})
            return
        file={'/':'揽时.html','/揽时.html':'揽时.html','/项目报告.html':'项目报告.html'}.get(path)
        if file and (OUT/file).is_file():
            self.reply(200,(OUT/file).read_bytes())
        else:
            self.reply(404,{'error':'not found'})

    def do_POST(self):
        if not self.allowed():return
        if self.path!='/predict':
            return self.reply(404,{'error':'not found'})
        if self.headers.get_content_type()!='application/json':
            return self.reply(415,{'error':'请使用 JSON'})
        try:
            size=int(self.headers.get('Content-Length',0))
            if not 0<size<=16384:
                raise ValueError('订单数据长度无效')
            order=json.loads(self.rfile.read(size))
            self.reply(200,self.predictor.forecast(order))
        except (ValueError,TypeError,OverflowError) as exc:
            self.reply(400,{'error':str(exc)})
        except Exception:
            self.reply(500,{'error':'模型运行失败，请检查本机环境和数据'})

    def log_message(self,*args):
        pass

def main():
    cli=argparse.ArgumentParser(description='揽时 · 本机订单预测服务')
    cli.add_argument('--order')
    cli.add_argument('--file')
    cli.add_argument('--serve',type=int,metavar='PORT')
    cli.add_argument('--open',action='store_true')
    args=cli.parse_args()
    predictor=Predictor()
    if args.serve:
        Handler.predictor=predictor
        url=f'http://127.0.0.1:{args.serve}/#service'
        with ThreadingHTTPServer(('127.0.0.1',args.serve),Handler) as server:
            print('揽时 '+url,flush=True)
            if args.open:
                import webbrowser
                webbrowser.open(url)
            try:server.serve_forever()
            except KeyboardInterrupt:pass
        return
    if not (args.order or args.file):
        cli.error('请提供 --order、--file 或 --serve')
    order=json.loads(args.order or Path(args.file).read_text(encoding='utf8'))
    print(json.dumps(predictor.forecast(order),ensure_ascii=False,indent=2))

if __name__=='__main__':
    main()
