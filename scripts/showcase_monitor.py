# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""Small metrics-only overlay for the local showcase. Never change the business containers."""
import base64
import json
from pathlib import Path
import secrets
import subprocess
import time
from urllib import error, request
from urllib.parse import urlencode

GRAFANA = 'http://127.0.0.1:23000'
PROMETHEUS = 'http://127.0.0.1:29090'
VIEWER = 'esep-viewer'
UNITS = ('postgres-exporter', 'redis-exporter', 'kafka-exporter', 'prometheus', 'grafana')


def overlay(root, lab):
    # Reuse the pinned services and compact targets. Do not enable the unrelated OTLP pipeline.
    source = json.loads((root / 'compose.monitoring.yaml').read_text())
    services = {name: source['services'][name] for name in UNITS}
    for item in services.values():
        item['profiles'] = ['monitoring']
    cfg = root / 'infrastructure/observability'
    prom = services['prometheus']
    prom['ports'] = ['127.0.0.1:29090:9090']
    prom['volumes'] = [f'{cfg}/prometheus-compact.yaml:/etc/prometheus/prometheus.yaml:ro',
                       f'{cfg}/alerts.yaml:/etc/prometheus/alerts.yaml:ro', 'platform-prometheus:/prometheus']
    grafana = services['grafana']
    grafana['ports'] = ['127.0.0.1:23000:3000']
    grafana['environment'].update(GF_USERS_AUTO_ASSIGN_ORG_ROLE='Viewer', GF_AUTH_BASIC_ENABLED='true',
                                  GF_SECURITY_COOKIE_SAMESITE='strict', GF_PLUGINS_PREINSTALL_DISABLED='true')
    grafana['volumes'] = ['platform-grafana:/var/lib/grafana',
                          f'{cfg}/grafana/provisioning/dashboards:/etc/grafana/provisioning/dashboards:ro',
                          f'{root}/infrastructure/showcase/prometheus.yaml:/etc/grafana/provisioning/datasources/esep.yaml:ro',
                          f'{cfg}/grafana/dashboards:/var/lib/grafana/dashboards:ro']
    path = lab / 'monitoring.json'
    path.write_text(json.dumps(dict(services=services, volumes={'platform-grafana': {}, 'platform-prometheus': {}})))
    return path


def api(base, endpoint, login=None, data=None):
    req = request.Request(base + endpoint)
    if login:
        encoded = base64.b64encode((':'.join(login)).encode()).decode()
        req.add_header('Authorization', 'Basic ' + encoded)
    if data is not None:
        req.add_header('Content-Type', 'application/json')
        req.data = json.dumps(data).encode()
    # Local requests only. Never forward Basic credentials to a proxy or a redirect.
    opener = request.build_opener(request.ProxyHandler({}), NoRedirect())
    with opener.open(req, timeout=6) as response:
        return json.load(response)


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def wait_for(check, message, seconds=120):
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        try:
            if check():
                return
        except (OSError, ValueError):
            pass
        time.sleep(3)
    raise RuntimeError(message)


def provision(lab, admin_password):
    path = lab / 'ESEP-access.txt'
    if path.is_symlink() or not path.is_file() or path.stat().st_mode & 0o077:
        raise RuntimeError('Run demo.py access first. Private access file required.')
    admin = ('platform-operator', admin_password)
    wait_for(lambda: api(GRAFANA, '/api/health')['database'] == 'ok', 'Grafana not ready')
    try:
        user = api(GRAFANA, '/api/users/lookup?loginOrEmail=' + VIEWER, admin)
    except error.HTTPError as exc:
        if exc.code != 404:
            raise
        user = None
    stored = [line.split()[-1] for line in path.read_text().splitlines() if line.startswith(VIEWER + ' ')]
    if len(stored) > 1 or (not stored and user):
        raise RuntimeError('Existing Grafana viewer requires its original access file')
    if not stored:
        stored.append(secrets.token_urlsafe(24))
        with path.open('a') as output:
            print('\nGrafana http://localhost:23000/ (Viewer)', file=output)
            print(VIEWER, stored[0], file=output)
    if not user:
        api(GRAFANA, '/api/admin/users', admin, {
            'name': 'ESEP Viewer', 'email': 'viewer@esep.invalid', 'login': VIEWER, 'password': stored[0]})
    print('Private Grafana access file:', path)


def check_viewer(lab):
    path = lab / 'ESEP-access.txt'
    if path.is_symlink() or not path.is_file() or path.stat().st_mode & 0o077:
        raise RuntimeError('Private access file required')
    stored = [line.split()[-1] for line in path.read_text().splitlines() if line.startswith(VIEWER + ' ')]
    if len(stored) != 1:
        raise RuntimeError('Use demo.py monitor to provision the viewer')
    login = (VIEWER, stored[0])
    if api(GRAFANA, '/api/user', login)['isGrafanaAdmin'] or [
            org['role'] for org in api(GRAFANA, '/api/user/orgs', login)] != ['Viewer']:
        raise RuntimeError('Grafana account must have Viewer access only')
    wait_for(lambda: any(x.get('uid') == 'esep-platform' for x in api(GRAFANA, '/api/search', login)),
             'ESEP dashboard not provisioned')
    dashboard = api(GRAFANA, '/api/dashboards/uid/esep-platform', login)
    print('Grafana http://localhost:23000' + dashboard['meta']['url'],
          '· Viewer ·', dashboard['dashboard']['title'])
    for metric in ('http_server_requests_seconds_count', 'http_server_requests_seconds_bucket',
                   'hikaricp_connections_active', 'hikaricp_connections_pending',
                   'esep_outbox_oldest_seconds', 'kafka_consumergroup_lag'):
        query = urlencode({'query': 'count(' + metric + ')'})
        rows = api(GRAFANA, '/api/datasources/proxy/uid/prometheus/api/v1/query?' + query, login)['data']['result']
        # Empty series may be legitimate before the first events. Never substitute zeros.
        print(metric, '· series', rows[0]['value'][1] if rows else 'unavailable')


def targets():
    rows = api(PROMETHEUS, '/api/v1/targets?state=active')['data']['activeTargets']
    expected = {'user:8083', 'ledger:8082', 'notification:8084', 'analytics:8085', 'gateway:8080',
                'gateway-2:8080', 'postgres-exporter:9187', 'redis-exporter:9121', 'kafka-exporter:9308'}
    return (len(rows) == len(expected) and {row['labels']['instance'] for row in rows} == expected
            and all(row['health'] == 'up' for row in rows))


def monitor(action, root: Path, lab: Path, dc, env):
    command = dc + ['-f', overlay(root, lab), '--profile', 'monitoring']
    if action == 'monitor-stop':
        subprocess.run(command + ['stop', *UNITS], cwd=lab, check=True)
        return
    if action == 'monitor':
        subprocess.run(command + ['up', '-d', '--no-deps', '--no-build', *UNITS], cwd=lab, check=True)
        provision(lab, env['GRAFANA_ADMIN_PASSWORD'])
    wait_for(targets, 'Some Prometheus targets are unavailable. Check http://localhost:29090/targets')
    print('Prometheus http://localhost:29090/ · 9/9 targets UP')
    check_viewer(lab)
