import json,sys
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
tpl=p['changes'][0]
def blank(id_,title,paths,dep,reason):
    s=dict(tpl);s.update(id=id_,title=title,paths=paths,depends_on=dep,method="manual",tools=[],reason=reason,contracts=["B1"],risk="",impacts=["unknown"],verification="",rollback="",check_ids=[],operation_ids=[])
    return s
# LLM lists the CLI step FIRST (depends on C1) to show that GAICA fixes the order
p['changes']=[blank("C2","CLI argparse",["wc.py","tests/"],["C1"],"Entrada CLI"),blank("C1","Nucleo count_words",["wc.py","tests/"],[],"Funcion pura")]
tc=p['testing']['cases'][0]
mk=lambda i,k,s,e,r:dict(tc,id=i,contract_id="B1",kind=k,scenario=s,expected=e,test_ref=r,check_id="")
ref=sys.argv[1] if len(sys.argv)>1 else "tests/test_wc.py::test_nominal"
p['testing']['cases']=[mk("T1","nominal","fichero con 3 palabras","3",ref),mk("T2","negative","fichero inexistente","exit != 0","test_wc.T.test_missing"),mk("T3","boundary","fichero vacio","0","test_wc.T.test_empty")]
p['testing']['not_applicable']={"B1":{}}
p['targets']=[{"metric":"","target":"","verification":""}]
json.dump(p,open(f,'w'),indent=1)
