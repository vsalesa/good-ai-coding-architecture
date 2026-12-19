import json
f='.hms-state/audit/plan.json';p=json.load(open(f))
p.update(title="wordcount CLI",goal="CLI que cuenta palabras de un fichero",architecture="Layered / N-Tier",scaffold="No scaffold; stdlib only",constraints=["Solo biblioteca estandar"],unknowns=["Ninguna conocida"])
p['skill_discovery'].update(status="UNAVAILABLE",summary="No hay skills externas necesarias",queries=["python cli wordcount unittest"],candidates=[])
p['superpowers']=[{"skill":"brainstorming","status":"not invoked","evidence":"Fixture sin modelo anfitrion"}]
p['options']=[{"name":"Layered / N-Tier","evidence":"Brief: script de una pieza","tradeoff":"Simple, sin dependencias","decision":"recommended"}]
p['patterns']=[{"name":"Functional core","source":"Brief","reason":"Separar conteo y CLI","decision":"recommended"}]
for k in ('current','target'):
    p[k]={"nodes":[{"id":"app","label":"wc.py","evidence":"Greenfield"}],"edges":[]}
p['tools']=[{"id":"T1","name":"unittest","version":"stdlib","source":"python stdlib","operation":"run tests","decision":"use installed","reason":"nativo"}]
p['contracts']=[{"id":"B1","expected":"Cuenta palabras y falla si falta el fichero","baseline":"NE: greenfield","test":"unittest"}]
base=dict(p['changes'][0])
c1=dict(base,id="C1",title="Nucleo count_words",paths=["wc.py","tests/"],risk="low",depends_on=[],method="manual",tools=[],reason="Funcion pura",contracts=["B1"],verification="unittest",rollback="git restore",check_ids=["test"],operation_ids=[])
c2=dict(base,id="C2",title="CLI argparse",paths=["wc.py","tests/"],risk="low",depends_on=["C1"],method="manual",tools=[],reason="Entrada CLI",contracts=["B1"],verification="unittest",rollback="git restore",check_ids=["test"],operation_ids=[])
p['changes']=[c1,c2]
p['targets']=[{"metric":"tests","target":"todos pasan","verification":"unittest"}]
p['testing']={"frameworks":[{"name":"unittest","reason":"stdlib","evidence":"sin dependencias","check_ids":["test"]}],
"cases":[{"id":"T1","contract_id":"B1","kind":"nominal","scenario":"fichero con 3 palabras","expected":"3","test_ref":"tests/test_wc.py::test_nominal","check_id":"test"},
{"id":"T2","contract_id":"B1","kind":"negative","scenario":"fichero inexistente","expected":"exit != 0","test_ref":"tests/test_wc.py::test_missing","check_id":"test"},
{"id":"T3","contract_id":"B1","kind":"boundary","scenario":"fichero vacio","expected":"0","test_ref":"tests/test_wc.py::test_empty","check_id":"test"}],
"not_applicable":{"B1":{}}}
json.dump(p,open(f,'w'),indent=1)
