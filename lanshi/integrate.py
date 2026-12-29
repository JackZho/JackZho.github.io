from pathlib import Path
p=Path('pickup.py')
s=p.read_text(encoding='utf8')
p.write_text(s[:s.index('    import portable')]+s[s.index("    (OUT/'audit.json')"):],encoding='utf8')
p=Path('report.py')
s=p.read_text(encoding='utf8')
p.write_text(s[:s.index('    safe=json')]+"""    import portable
    portable.prepare(v)
    portable.publish()
"""+s[s.index('    dossier.render'):],encoding='utf8')
p=Path('portable.py')
s=p.read_text(encoding='utf8').replace('def prepare():','def prepare(v=None):').replace('    v=evaluate(d)','    v=evaluate(d) if v is None else v.copy()')
p.write_text(s,encoding='utf8')
