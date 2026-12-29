from pathlib import Path
def patch(name,*pairs):
 s=Path(name).read_text(encoding='utf-8-sig')
 for x,y in pairs:
    assert x in s,x
    s=s.replace(x,y,1)
 Path(name).write_text(s,encoding='utf8')
s=Path('local.js').read_text(encoding='utf8')
patch('local.js',
 ('seconds=0,separate=false)','seconds=0,separate=false,history=incrementHistory(day))'),
 ('for(const [i,t,end] of pool)','for(const [i,t,end,extra] of history)'),
 ('const x=archive[i],clock','const x=extra||archive[i],clock'),
 ("day>'2026-11-01'?'历史止于 11 月 2 日，远期外推未验证。':","day>'2026-11-01'?incrementNotice(day):"),
 (s[s.index(" $('pickupAsk').onsubmit"):s.index(" $('lookup').oninput")],""),
 (s[s.index('// Parse a deliberately'):s.index('function carrierComparison')],""),
 ("$('svForm').onsubmit=e=>{e.preventDefault();run()};run()","$('svForm').onsubmit=e=>{e.preventDefault();run()};run();mountPickupDialog()"),
 ("$('support').innerHTML=supportView","window.mountVersionCheck?.();\n  $('support').innerHTML=riskTicket(day,h,brand,zone,key,x.下单)+supportView"),
 ('浏览器在内存中完成预测，不写查询日志，不发网络请求。','离线版在内存中试算，不写查询日志，不发网络请求。本机服务仅连接本机，点击保存后才将匿名批次写进本机版本库。'),
 ('新增月份需重新训练、校准、核验日期范围及编号；当前快照不能自动获取新订单。','“增量更新”支持手动导入已完成订单。离线版刷新后清空。双击启动揽时.cmd 可保存本机版本、回退，并在预测页调用按月重拟合的模型校核。迁移、预警与增量对照实验分别运行 transfer_plus.py、risk_model.py 和 evidence.py。'))
patch('workbench.js',
 ("audit:'M4","increment:'M12 3v12m-5-5 5 5 5-5M4 15v6h16v-6',audit:'M4"),
 ("manual:'复现与合规'","increment:'增量更新',manual:'复现与合规'"),
 ("{audit:governance","{increment:incrementPage,audit:governance"),
 ("'下单分段','等待分层'","'下单分段','等待分层','日期判断','预警分组'"),
 ('${verdict(a)}${experimentsView()}','${verdict(a)}${evidenceView(a)}${transferStudy()}${experimentsView()}'),
 ('  $("early").onclick','  wireTransferStudy();\n  $("early").onclick'),
 ('来自历史回放。', '来自历史回放。'),
 ("来自历史回放。',`","来自历史回放。',`${riskDesk()}"),
 ("  $('risk').oninput=", "  wireRiskDesk();\n  $('risk').oninput="),
 ('const initial=location.hash','setExperimentLabels();\nconst initial=location.hash'),
 ("'shiftMin','case'","'shiftMin','riskBudget','case'"))
patch('portable.py',
 ('import transfer, robustness, boundary','import transfer, robustness, boundary, evidence, risk_model, transfer_plus\n    evidence.run()\n    risk_model.run()\n    transfer_plus.run()'),
 ("    sensitivity=OUT", """    for label,source in [('transferPlus','transfer_plus'),('evidence','evidence'),('alerts','risk_model')]:
        experiment[label]=json.loads((OUT/(source+'.json')).read_text(encoding='utf8'))
    if len(experiment['alerts']['scores'])!=len(rows) or len(experiment['evidence']['entries'])!=len(rows):
        raise ValueError('预警与增量样本不匹配，请重建')
    sensitivity=OUT"""),
 ("(ROOT/'local.js').read_text(encoding='utf8')","'\\n'.join((ROOT/n).read_text(encoding='utf-8-sig') for n in ('local.js','increment.js','dialog.js','transfer_view.js','evidence.js'))"))
patch('report.py',("read('workbench.css')","'\\n'.join(read(n) for n in ('workbench.css','dialog.css','increment.css','transfer_view.css','evidence.css'))"))
patch('package_review.py',('paper_plot.py 报告模板.dotx','''paper_plot.py 报告模板.dotx
启动揽时.cmd increment.js increment.css check_increment.py version_store.py test_version_store.py online.js
dialog.js dialog.css check_dialog.py transfer_plus.py test_transfer_plus.py transfer_view.js transfer_view.css
risk_model.py test_risk_model.py evidence.py evidence.js evidence.css check_enhanced.py test_evidence.py'''))
patch('reproduce.py',("        execute('check_matrix.py')","        for script in ['check_dialog.py','check_increment.py','check_enhanced.py','check_matrix.py']:\n            execute(script)"))

