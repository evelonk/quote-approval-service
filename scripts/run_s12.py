"""Run from the repository root with Docker Desktop, after building M3_IMAGE."""
import base64
import hashlib
import json
import os
import secrets
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

root = Path.cwd()
docs = root / 'docs/evidence/s12'
out = Path(os.environ.get('M3_RESULTS', docs / 'run'))
out.mkdir(exist_ok=False)
image = os.environ.get('M3_IMAGE', 'qas-m3-dec06:release')
zap = os.environ.get('ZAP_IMAGE', 'ghcr.io/zaproxy/zaproxy:stable')
project = 'qas-s12-' + secrets.token_hex(4)
password = secrets.token_urlsafe(24)
env = dict(os.environ, M3_IMAGE=image, DEMO_PASSWORD=password, POSTGRES_PASSWORD=secrets.token_urlsafe(24))
compose = ['docker','compose','-p',project,'-f','compose.yaml','-f',str(docs/'compose.yaml')]

def run(args, **kw):
    return subprocess.run(args, env=env, text=True, check=True, **kw)

def read(*args):
    return run(list(args),capture_output=True).stdout.strip()

def save(name, value):
    (out/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')

try:
    run(compose+['up','-d','--no-build','--wait'])
    cid = read(*compose,'ps','-q','api')
    info=json.loads(read('docker','inspect',cid))[0]
    net=project+'_default'
    assert list(info['NetworkSettings']['Networks'])==[net]
    assert not any(info['NetworkSettings']['Ports'].values())
    assert read('docker','network','inspect','--format','{{.Internal}}',net)=='true'
    target=read('docker','image','inspect','--format','{{.Id}}',image)
    assert info['Image']==target
    meta=dict(source_sha256={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [*sorted((root/'app').glob('*.py')), root/'Dockerfile', root/'constraints.txt', root/'requirements.txt',root/'scripts/smoke_core.py', docs/'compose.yaml']},commit=read('git','rev-parse','HEAD'),utc=datetime.now(timezone.utc).isoformat(),
              image=target,network=net,internal=True,ports=info['NetworkSettings']['Ports'],
              user=info['Config']['User'],privileged=info['HostConfig']['Privileged'],
              mounts=info['Mounts'],packages=json.loads(read(*compose,'exec','-T','api','python','-c',
              'import importlib.metadata as m,json; print(json.dumps(sorted(d.metadata["Name"] for d in m.distributions())))')))
    save('runtime.json',meta)
    smoke=(root/'scripts/smoke_core.py').read_text()
    with (out/'scenario.txt').open('w') as f:
        run(compose+['exec','-T','api','python','-'],input=smoke,stdout=f)
    probe = """import os, base64, json, urllib.request, urllib.error
rows=[]
for role, expected in [('anonymous',401),('manager1',200),('lead',200),('client',403)]:
    headers={}
    if role!='anonymous':
        value=base64.b64encode((role+':'+os.environ['DEMO_PASSWORD']).encode()).decode()
        headers['Authorization']='Basic '+value
    for route in ['health','catalog']:
        req=urllib.request.Request('http://api:8000/'+route,headers=headers)
        try: res=urllib.request.urlopen(req,timeout=5)
        except urllib.error.HTTPError as error: res=error
        assert res.status==(expected if route=='catalog' else 200)
        rows.append(dict(role=role,route=route,status=res.status,headers=dict(res.headers)))
print(json.dumps(rows))"""
    save('http.json',json.loads(read(*compose,'exec','-T','api','python','-c',probe)))
    for role,code in [('anonymous',401),('manager1',200),('lead',200),('client',403)]:
        with tempfile.TemporaryDirectory() as tmp:
            work=Path(tmp);work.chmod(0o777)
            plan={'env':{'contexts':[{'name':'s12','urls':['http://api:8000'],'includePaths':['http://api:8000/(health|catalog)']}],
                         'parameters':{'failOnError':True,'progressToStdout':True}},
                  'jobs':[{'type':'requestor','requests':[{'url':'http://api:8000/health','method':'GET','responseCode':200},
                          {'url':'http://api:8000/catalog','method':'GET','responseCode':code}]},
                          {'type':'passiveScan-wait','parameters':{'maxDuration':2}},
                          {'type':'report','parameters':{'template':'traditional-json','reportDir':'/zap/wrk','reportFile':'report.json'}}]}
            args=['docker','run','--rm','--network',net,'-v',f'{work}:/zap/wrk:rw']
            if role!='anonymous':
                auth=base64.b64encode(f'{role}:{password}'.encode()).decode()
                for request in plan['jobs'][0]['requests']:
                    request['headers'] = ['Authorization: Basic <temporary-token>']
            rendered = json.dumps(plan)
            if role != 'anonymous':
                rendered = rendered.replace('<temporary-token>', auth)
            (work/'plan.yaml').write_text(rendered)
            r=subprocess.run(args+[zap,'zap.sh','-cmd','-autorun','/zap/wrk/plan.yaml'],env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            log=r.stdout.replace(password,'[redacted]')
            if role!='anonymous':log=log.replace(auth,'[redacted]')
            (out/(role+'.log')).write_text(log)
            if r.returncode != 0 or not (work/'report.json').exists():raise RuntimeError(role+' ZAP exit '+str(r.returncode))
            report=(work/'report.json').read_text()
            report = report.replace(password, '[redacted]')
            if role != 'anonymous':
                report = report.replace(auth, '[redacted]')
            assert password not in report and (role=='anonymous' or auth not in report)
            (out/(role+'.json')).write_text(report)
            save(role+'-plan.json',plan)
            print(role,r.returncode,flush=True)
    meta['zap_image']=read('docker','image','inspect','--format','{{.Id}}',zap)
    save('runtime.json',meta)
finally:
    run(compose+['down','--volumes'])
