#!/usr/bin/env python3
# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""Local-only showcase. Credentials and generated configuration stay outside Git."""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import secrets
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / '.platform-lab/showcase'
ID = LAB / 'infrastructure/keycloak'
EDGE = 'http://localhost:28081'
ISSUER = 'http://localhost:28180'
PROJECT = 'esep-showcase'
IDENTITY = 'esep-showcase-id'
DEMO = ROOT/'infrastructure/showcase'
sys.path.insert(0, str(ROOT / 'infrastructure/ops'))
import ops_common as ops

def run(*args, cwd=LAB, **kwargs):
    subprocess.run(args, check=True, cwd=cwd, **kwargs)

def project_ids(project):
    return ops.run(['docker', 'ps', '-aq', '--filter', 'label=com.docker.compose.project=' + project]).split()

def sandbox(text):
    # Render just the dedicated loopback ports and Docker namespaces. Keep the original
    # project guards in operational scripts effective for the corresponding LAB resources.
    text = text.replace('esep-platform-local', PROJECT).replace('esep-identity-dev', IDENTITY)
    text = re.sub(r'esep-platform-(\w+):local', r'esep-showcase-\1:local', text)
    return re.sub(r'\b(8180|1808[0-5]|19090)\b',
                  lambda m: '28180' if m[1] == '8180' else str(int(m[1]) + 10000), text)

def render(web, artifacts):
    # Allowlist public templates. Never copy a private .env, backup, or credential.
    files = ['compose.platform.yaml', 'compose.m1.yaml', 'infrastructure/edge/nginx.conf',
             'infrastructure/keycloak/compose.yaml', 'infrastructure/keycloak/keycloak.sh',
             'infrastructure/keycloak/validate.py', 'infrastructure/keycloak/realm/esep-realm.json',
             'infrastructure/keycloak/postgres-init.sql', 'infrastructure/platform/postgres-init.sql',
             'infrastructure/platform/compose.identity-m1.yaml', 'infrastructure/platform/configure-edge-client.py',
             'infrastructure/platform/init-env.py', 'infrastructure/platform/kafka/initialize-storage.py',
             'infrastructure/platform/kafka/init.sh', 'infrastructure/platform/kafka/start.sh',
             'infrastructure/ops/roles.sql', 'infrastructure/ops/ops_common.py',
             'infrastructure/ops/backup.py', 'infrastructure/ops/restore-verify.py',
             'tests/e2e/identity-flow.py', 'tests/contracts/validate.py', 'tests/financial/ledger-invariants.sql',
             'tests/performance/platform.js', 'tests/performance/run.py']
    files += [str(p.relative_to(ROOT)) for p in (ROOT/'contracts/events').glob('*.schema.json')]
    for name in files:
        target = LAB/name
        target.parent.mkdir(parents=True, exist_ok=True)
        text = sandbox((ROOT/name).read_text())
        if name == 'compose.platform.yaml':
            text = text.replace('build: ./', 'build: ../../')
            if artifacts:
                text = text.replace('esep-showcase-kafka:local', 'esep-platform-kafka:local')
        if name == 'infrastructure/keycloak/compose.yaml':
            text = text.replace('restart: unless-stopped', 'restart: "no"')
        target.write_text(text)
        target.chmod(0o644)  # public templates inside a private directory, readable in bind mounts
    services = {'web': {'build': {'args': {'VITE_API_URL': EDGE, 'VITE_OIDC_URL': ISSUER}}}}
    if artifacts:
        # Reuse the local JRE images only as runtimes. The code is always the verified local artifact.
        services['postgres'] = {'image': 'esep-platform-postgres:local'}
        for service in ('kafka', 'kafka-init'):
            services[service] = {'image': 'esep-platform-kafka:local'}
        for service in ('user', 'ledger', 'analytics', 'notification', 'gateway', 'gateway-2'):
            name = service.split('-')[0]
            module = 'api-gateway' if name == 'gateway' else name+'-service'
            jar, = (ROOT/'services'/module/'target').glob('*.jar')
            image = 'esep-platform-'+name+':local' if name in ('gateway','ledger') else 'esep-platform-local-'+name+':latest'
            services[service] = {'image': image, 'volumes': [str(jar)+':/app/app.jar:ro']}
        services['web'].update(image='esep-showcase-edge:local', user='nginx', entrypoint=['nginx'],
            command=['-g', 'daemon off;'], volumes=[str(web/'dist')+':/usr/share/nginx/html:ro',
            str(web/'infrastructure/nginx.conf')+':/etc/nginx/nginx.conf:ro'],
            healthcheck={'test':['CMD-SHELL','wget -qO- http://127.0.0.1:8080/health | grep -q healthy']})
    (LAB/'override.json').write_text(json.dumps({'services': services}))
    database = services.get('postgres', {'image':'esep-showcase-postgres:local'})
    (ID/'override.json').write_text(json.dumps({'services':{'keycloak-db':database}}))
    registration_files()

def registration_files():
    # Only the private copy gets the theme, the internal mailbox and the local registration UI.
    path = LAB/'override.json'
    model = json.loads(path.read_text())
    services = model['services']
    services['web']['build']['args']['VITE_DEMO_REGISTRATION'] = 'true'
    services['demo-mail'] = {
        'image':'esep-showcase-mail:local', 'build':str(DEMO/'mail'),
        'networks':['default','identity'], 'mem_limit':'48m',
        'read_only':True, 'cap_drop':['ALL'], 'security_opt':['no-new-privileges:true'],
        'healthcheck':{'test':['CMD','python','-c',
            'import socket; [socket.create_connection(("127.0.0.1",p),2).close() for p in (1025,8025)]'],
            'interval':'10s','timeout':'4s','retries':6}
    }
    path.write_text(json.dumps(model))
    path = ID/'override.json'
    model = json.loads(path.read_text())
    model['services']['keycloak'] = {
        'volumes':[str(DEMO/'theme/esep')+':/opt/keycloak/themes/esep:ro'],
        'command':['start-dev','--import-realm','--spi-theme--cache-themes=false',
                   '--spi-theme--cache-templates=false','--spi-theme--static-max-age=-1']
    }
    path.write_text(json.dumps(model))
    marker = '        location = /health'
    edge = sandbox((ROOT/'infrastructure/edge/nginx.conf').read_text())
    if edge.count(marker)!=1:
        raise RuntimeError('Showcase edge template changed')
    (LAB/'infrastructure/edge/nginx.conf').write_text(edge.replace(marker,(DEMO/'verification.conf').read_text()+marker))

def enable_registration():
    # Import-on-start intentionally skips existing realms. Use the admin API and preserve the database.
    check_owner()
    helper = runpy.run_path(str(ID/'validate.py'))
    if helper['BASE'] != ISSUER or ISSUER != 'http://localhost:28180':
        raise RuntimeError('Showcase Keycloak required')
    provider = json.loads(subprocess.check_output(dc(True)+['config','--format','json'],cwd=LAB))
    token = helper['admin_login'](provider['services']['keycloak']['environment'])
    _, api, roles = helper['verify_configuration'](token)
    base = ISSUER+'/admin/realms/esep'
    get = lambda suffix: helper['get_json'](base+suffix,token)
    def update(method,path,data=None):
        status = helper['request'](method,base+path,data,token=token)[0]
        if status not in (200,201,204):
            raise RuntimeError('Demo registration configuration failed. HTTP '+str(status))
    realm = get('')
    smtp = {'host':'demo-mail','port':'1025','from':'no-reply@demo.esep.invalid',
            'fromDisplayName':'Esep Demo','auth':'false','ssl':'false','starttls':'false'}
    if realm.get('smtpServer') and realm['smtpServer']!=smtp:
        raise RuntimeError('Refusing to replace existing SMTP settings')
    if realm.get('loginTheme') not in (None,'','esep'):
        raise RuntimeError('Refusing to replace a custom theme')
    if realm.get('registrationEmailAsUsername') or realm.get('duplicateEmailsAllowed') or not realm.get('loginWithEmailAllowed'):
        raise RuntimeError('Showcase requires separate usernames and unique email addresses with email login')
    # Keep Keycloak's built-in validators and all other user profile settings, including custom attributes.
    profile_path = '/users/profile'
    def username_rules(profile):
        return next(a for a in profile['attributes'] if a['name']=='username')['validations']
    profile = get(profile_path)
    rules = username_rules(profile)
    pattern = {'pattern':'^[^@]+$', 'error-message':'esepUsernameInvalid'}
    if rules.get('pattern') not in (None, pattern):
        raise RuntimeError('Refusing to replace an existing username validator')
    if 'pattern' not in rules:
        rules['pattern'] = pattern
        update('PUT',profile_path,profile)
    if username_rules(get(profile_path)).get('pattern') != pattern:
        raise RuntimeError('Showcase username validation missing')
    group = 'esep-showcase-users'
    def matching():
        return [g for g in get('/groups?search='+group+'&exact=true') if g['path']=='/'+group]
    if not matching():
        update('POST','/groups',{'name':group})
    selected, = matching()
    group_id = selected['id']
    mapping = '/groups/'+group_id+'/role-mappings/clients/'+api['id']
    granted = {role['name'] for role in get(mapping+'/composite')}
    if granted-{'USER'}:
        raise RuntimeError('Unexpected elevated demo group')
    if not granted:
        update('POST',mapping,[roles['USER']])
    if group_id not in {g['id'] for g in get('/default-groups')}:
        update('PUT','/default-groups/'+group_id)
    settings = dict(registrationAllowed=True, verifyEmail=True, loginTheme='esep', smtpServer=smtp,
                    internationalizationEnabled=True, supportedLocales=['en', 'ru'], defaultLocale='en')
    def configured(data):
        return all(set(data.get(k, [])) == set(v) if k == 'supportedLocales' else data.get(k) == v
                   for k,v in settings.items())
    if not configured(realm):
        update('PUT','',settings)
    actual = get('')
    if not configured(actual) or {r['name'] for r in get(mapping+'/composite')}!={'USER'}:
        raise RuntimeError('Demo registration readback failed')
    print('Demo registration active with email verification and USER group')

def apply_registration():
    registration_files()
    run(*dc(),'build','demo-mail')
    run(*dc(),'up','-d','--no-deps','--no-build','--wait','demo-mail')
    edge = ops.container(PROJECT,'edge')['Id']
    run('docker','exec',edge,'nginx','-t')
    run('docker','exec',edge,'nginx','-s','reload')
    run(*dc(True),'up','-d','--no-deps','--no-build','--wait','--wait-timeout','300','keycloak')
    enable_registration()

def dc(identity=False):
    if identity:
        return ['docker','compose','-p',IDENTITY,'--env-file',ID/'.env','-f',ID/'compose.yaml',
                '-f',LAB/'infrastructure/platform/compose.identity-m1.yaml','-f',ID/'override.json']
    return ['docker','compose','-p',PROJECT,'--env-file',LAB/'.env.platform','-f','compose.platform.yaml',
            '-f','compose.m1.yaml','-f','override.json']

def check_owner():
    if not (LAB/'owner').is_file() or (LAB/'owner').read_text() != str(ROOT):
        raise RuntimeError('Initialize this isolated demo first')
    for project in (PROJECT, IDENTITY):
        for cid in project_ids(project):
            model = json.loads(ops.run(['docker','inspect',cid.decode()]))[0]
            directory = model['Config']['Labels']['com.docker.compose.project.working_dir']
            if Path(directory).resolve() not in (LAB, ID):
                raise RuntimeError('Another Docker project uses the demo name')

def access():
    path = LAB/'ESEP-access.txt'
    if path.is_symlink() or (path.exists() and path.stat().st_mode & 0o077):
        raise RuntimeError('Unexpected access file permissions')
    if not path.exists():
        values = ops.environment(ID/'.env')
        users = credentials()
        with path.open('x') as output:
            print('Local ESEP showcase only. Keep this file private.', file=output)
            print(EDGE+'/#/login', file=output)
            for name in ('alice','bob','operator'):
                print(name, users[name], file=output)
            print(ISSUER+'/admin/ (master → esep)', file=output)
            print(values['KC_ADMIN_USERNAME'], values['KC_ADMIN_PASSWORD'], file=output)
    print('Private access file:', path)

def credentials():
    path = LAB/'logins.json'
    if path.is_symlink() or path.stat().st_mode & 0o077:
        raise RuntimeError('Private demo logins required')
    return json.loads(path.read_text())

def resume():
    # Start existing containers by ID. Do not replace images, volumes or one-time initializers.
    groups = [(IDENTITY, ['keycloak-db']), (PROJECT, ['postgres','kafka','redis','web','demo-mail']),
              (IDENTITY, ['keycloak']), (PROJECT, ['user','ledger','notification','analytics']),
              (PROJECT, ['gateway','gateway-2']), (PROJECT, ['edge'])]
    init = ops.container(PROJECT,'kafka-init')['State']
    if init['Status'] != 'exited' or init['ExitCode'] != 0:
        raise RuntimeError('Kafka initialization incomplete. Check status before resuming')
    for project,names in groups:
        rows = [ops.container(project,name) for name in names]
        stopped = [row['Id'] for row in rows if not row['State']['Running']]
        if stopped:
            ops.run(['docker','start',*stopped])
        deadline = time.monotonic()+300
        while True:
            states = json.loads(ops.run(['docker','inspect',*[row['Id'] for row in rows]]))
            if all(row['State'].get('Health',{}).get('Status')=='healthy' for row in states):
                break
            if time.monotonic()>deadline or any(not row['State']['Running'] for row in states):
                raise RuntimeError('Check demo health for '+', '.join(names))
            time.sleep(2)
    print('Showcase ready at '+EDGE)

def start(web, artifacts):
    if not (web/'Dockerfile').is_file() or json.loads((web/'package.json').read_text())['name'] != 'esep-web':
        raise RuntimeError('Pass the matching esep-web checkout via --web')
    if not (LAB/'owner').exists():
        volumes = ops.run(['docker','volume','ls','-q']).decode().splitlines()
        networks = ops.run(['docker','network','ls','--format','{{.Name}}']).decode().splitlines()
        if any(project_ids(x) for x in (PROJECT, IDENTITY)) or any(x.startswith(PROJECT) for x in volumes+networks):
            raise RuntimeError('Existing showcase resources require their original private directory')
        (LAB/'owner').write_text(str(ROOT))
    check_owner()
    render(web, artifacts)
    if not (LAB/'.env.platform').exists():
        run(sys.executable, 'infrastructure/platform/init-env.py', '--frontend-dir', web)
    if Path(ops.environment(LAB/'.env.platform')['PLATFORM_FRONTEND_CONTEXT']) != web:
        raise RuntimeError('Original demo frontend path required')
    if not (ID/'.env').exists():
        run('bash', ID/'keycloak.sh', 'init')
    for path in (LAB/'.env.platform', ID/'.env'):
        for key in ops.environment(path):
            os.environ.pop(key, None)
    if PROJECT+'_platform-kafka' not in ops.run(['docker','volume','ls','-q']).decode().splitlines():
        run(sys.executable, 'infrastructure/platform/kafka/initialize-storage.py','--new-synthetic')
    run(*dc(),'config','-q')
    if artifacts:
        run('npm','run','build',cwd=web, env=dict(os.environ,VITE_API_URL=EDGE,VITE_OIDC_URL=ISSUER,
            VITE_DEMO_REGISTRATION='true',VITE_AUTH_MODE='keycloak',VITE_OIDC_REALM='esep',VITE_OIDC_CLIENT_ID='esep-platform-web'))
        for item in (web/'dist').rglob('*'):
            if not item.is_symlink():
                item.chmod(0o755 if item.is_dir() else 0o644)
        builds = ('edge','redis','demo-mail')
    else:
        builds = ('postgres','kafka','edge','redis','demo-mail','user','ledger','notification','analytics','gateway','web')
    for name in builds:
        run(*dc(),'build',name)
    run(*dc(True),'up','-d','--no-build','--wait','--wait-timeout','300')
    run(sys.executable,'infrastructure/platform/configure-edge-client.py','--identity-dir', ID)
    run(*dc(),'up','-d','--no-build','--wait','--wait-timeout','480')
    print('Showcase ready at '+EDGE, flush=True)

def seed():
    # Use the real realm, public Code + PKCE and normal business APIs. Reuse keys on resume.
    helper = runpy.run_path(str(ID/'validate.py'))
    test = runpy.run_path(str(LAB/'tests/e2e/identity-flow.py'))
    request, check = helper['request'], helper['check']
    api, wait = test['api'], test['wait']
    provider = json.loads(subprocess.check_output(dc(True)+['config','--format','json'],cwd=LAB))
    admin = helper['admin_login'](provider['services']['keycloak']['environment'])
    _, client, roles = helper['verify_configuration'](admin)
    path = LAB/'logins.json'
    if not path.exists():
        with path.open('x') as stream:
            json.dump({name:secrets.token_urlsafe(24) for name in ('operator','alice','bob')},stream,indent=2)
    users = credentials()
    tokens, accounts = {}, {}
    for name, password in users.items():
        role = 'ADMIN' if name=='operator' else 'USER'
        base = ISSUER+'/admin/realms/esep/users'
        people = helper['get_json'](base+'?exact=true&username='+name,admin)
        if not people:
            code, headers, _ = request('POST',base,dict(username=name,firstName=name.title(),lastName='Demo',
                enabled=True,emailVerified=True,email=name+'@example.invalid',
                credentials=[dict(type='password',value=password,temporary=False)]),token=admin)
            check(code==201,'Synthetic identity creation failed')
            url = headers['Location']+'/role-mappings/clients/'+client['id']
            check(request('POST',url,[roles[role]],token=admin)[0]==204,'Demo role assignment failed')
        token = helper['login']('esep','esep-web',helper['CALLBACK'],name,password)['access_token']
        tokens[name] = token
        code, profile = api(EDGE,'/api/auth/me',token)
        check(code==200 and profile['role']==role,'Profile allocation failed')
        wait(lambda:api(EDGE,'/api/accounts',token)[0]==200,'Identity projection pending',60)
        if role=='ADMIN':
            continue
        existing = api(EDGE,'/api/accounts',token)[1]
        for currency in (['KZT','USD'] if name=='alice' else ['KZT']):
            account = next((a for a in existing if a['currency']==currency and a['status']=='ACTIVE'),None)
            if not account:
                code, account = api(EDGE,'/api/accounts',token,dict(currency=currency))
                check(code==201,'Account creation failed')
            accounts[name,currency] = account['id']
    def post(route, actor, key, **body):
        code, _ = api(EDGE, '/api/'+route, tokens[actor], body, 'demo-v1-'+key)
        check(code in (200,201),'Demo operation failed. Inspect existing state before retrying')
    for (name, currency), account in accounts.items():
        post('deposits','operator','fund-'+str(account),accountId=account,
             amount='25000.0000' if currency=='KZT' else '125.5000')
    a, b = accounts['alice','KZT'], accounts['bob','KZT']
    for index, amount in enumerate(('1200.0000','20.1234','85.1000')):
        post('transfers','alice','send-'+str(index),fromAccountId=a,toAccountId=b,amount=amount)
    post('transfers','bob','return',fromAccountId=b,toAccountId=a,amount='100.0000')
    wait(lambda:len(api(EDGE,'/api/notifications',tokens['alice'])[1])>=4,'Notification catch-up',60)
    wait(lambda:bool(api(EDGE,'/api/analytics/spending?currency=KZT',tokens['alice'])[1]),'Analytics catch-up',60)
    print('Ready at '+EDGE+' · alice KZT #'+str(a)+' · bob KZT #'+str(b))
    access()

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['up','web-update','stop','status','seed','e2e','load','contracts','resume','access','ui','signup-test','money-test','registration','monitor','monitor-stop','monitor-status'])
    p.add_argument('--web',type=Path,default=ROOT.parent/'esep-web')
    p.add_argument('--artifacts',action='store_true',help='Use locally verified JARs and existing platform runtime images')
    p.add_argument('--cases',nargs='+')
    args=p.parse_args()
    ops.local_daemon()
    os.umask(0o077)
    ops.private_dir(ROOT/'.platform-lab')
    ops.private_dir(LAB)
    # Do not let a developer shell redirect Compose to a different checkout or credential set.
    for path in (LAB/'.env.platform', ID/'.env'):
        if path.is_file():
            for key in ops.environment(path):
                os.environ.pop(key, None)
    web=args.web.resolve()
    if args.action=='up':
        start(web,args.artifacts)
        seed()
        enable_registration()
        return
    check_owner()
    if args.action.startswith('monitor'):
        from showcase_monitor import monitor
        if args.action == 'monitor':
            if not ops.container(PROJECT,'edge')['State']['Running']:
                raise RuntimeError('Start the showcase before enabling monitoring')
            access()
        return monitor(args.action, ROOT, LAB, dc(), ops.environment(LAB/'.env.platform'))
    if args.action=='web-update':
        if Path(ops.environment(LAB/'.env.platform')['PLATFORM_FRONTEND_CONTEXT']).resolve() != web:
            raise RuntimeError('Original demo frontend path required')
        if 'volumes' in json.loads((LAB/'override.json').read_text())['services']['web']:
            raise RuntimeError('This checkout uses local artifacts. Use up --artifacts instead.')
        run(*dc(), 'build', 'web')
        run(*dc(), 'up', '-d', '--no-deps', '--no-build', '--wait', 'web')
        edge = ops.container(PROJECT, 'edge')
        if edge['State']['Running']:
            run('docker', 'exec', edge['Id'], 'nginx', '-s', 'reload')
        return
    if args.action=='access':
        return access()
    if args.action=='resume':
        return resume()
    if args.action in ('stop','status'):
        for identity in (False,True):
            run(*dc(identity), 'stop' if args.action=='stop' else 'ps')
        return
    for project,service in [(IDENTITY,'keycloak'),(PROJECT,'edge'),(PROJECT,'postgres')]:
        if not ops.container(project,service)['State']['Running']:
            raise RuntimeError('Start the isolated demo first')
    if args.action=='registration':
        apply_registration()
    elif args.action=='seed':
        seed()
    elif args.action in ('ui','signup-test','money-test'):
        if Path(ops.environment(LAB/'.env.platform')['PLATFORM_FRONTEND_CONTEXT']).resolve() != web:
            raise RuntimeError('Use the original demo web directory')
        spec = 'showcase'
        env = dict(os.environ,E2E_BASE_URL=EDGE)
        if args.action=='money-test':
            spec = 'showcase-money'
            env['ESEP_SHOWCASE_MONEY'] = '1'
            for name, value in credentials().items():
                if name in ('operator', 'alice', 'bob'):
                    env['ESEP_SHOWCASE_' + name.upper()] = value
        elif args.action=='signup-test':
            spec = 'showcase-registration'
            env['ESEP_DEMO_SIGNUP']='1'
        else:
            env['ESEP_SHOWCASE_LOGIN']=credentials()['alice']
        run('npm','run','e2e','--','e2e/'+spec+'.spec.ts',cwd=web,env=env)
    elif args.action=='contracts':
        run(sys.executable,'tests/contracts/validate.py','--live')
    elif args.action=='load':
        run(sys.executable,'tests/performance/run.py','--identity-dir',ID,*(['--cases']+args.cases if args.cases else []))
    elif args.action=='e2e':
        run(sys.executable,'tests/e2e/identity-flow.py','--identity-dir',ID,'--notification-url','http://localhost:28084',
            '--analytics-url','http://localhost:28085','--gateway-url',EDGE,'--frontend-dir',web,'--broker-recovery',
            env=dict(os.environ,ESEP_TEST_ISSUER_ORIGIN=ISSUER))

if __name__=='__main__':
    try:
        main()
    except Exception as error:
        print('FAIL: '+(str(error) if isinstance(error,RuntimeError) else type(error).__name__))
        raise SystemExit(1)
