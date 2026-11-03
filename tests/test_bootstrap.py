"""Isolated bootstrap tests: all deployment I/O is mocked."""
import copy
import io
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {name: (ROOT / 'scripts' / f'bootstrap_{name}.py').read_text()
           for name in ('dashboards_user', 'ingestion')}
HASH = '$2y$12$' + 'a' * 53
USERS = {'_meta': {'type': 'internalusers', 'config_version': 2},
         'admin': {'hash': 'synthetic-admin-hash'},
         'kibanaserver': {'hash': 'synthetic-old-hash', 'reserved': True}}
ENDPOINTS = ['/_plugins/_security/api/' + suffix for suffix in (
    'internalusers/twl_ingest', 'roles/twl_cowrie_ingest',
    'rolesmapping/twl_cowrie_ingest')]


class BootstrapTests(unittest.TestCase):
    def execute(self, name, optimize=0, mode='--apply-fresh-install',
                users=None, statuses=None, transport=None, post_mismatch=False,
                bad_hash=False, credentials=None, final_mismatch=False):
        calls = []
        reads = []
        live = copy.deepcopy(USERS if users is None else users)
        queries = 0
        env = ('OPENSEARCH_USERNAME=kibanaserver\nOPENSEARCH_PASSWORD=' + 'x' * 24
               + '\nOPENSEARCH_INITIAL_ADMIN_PASSWORD=synthetic-admin\n'
               'COWRIE_INGEST_USER=twl_ingest\nCOWRIE_INGEST_PASSWORD=synthetic-ingest\n')

        def read(path, *args, **kwargs):
            reads.append(str(path))
            if path.name.startswith('.env'):
                return env if credentials is None else credentials
            if path.name.endswith('.json') and path.parent.name == 'security':
                return '{}'
            raise AssertionError('Unexpected filesystem read')

        def run(command, **kwargs):
            nonlocal queries
            calls.append((command, kwargs))
            if 'curl' in command and '--config' not in command:
                queries += 1
                value = copy.deepcopy(live)
                if (queries == 2 and post_mismatch) or (queries == 3 and final_mismatch):
                    value['admin']['hash'] = 'changed-during-preparation'
                output = json.dumps({'_source': {'internalusers': value}})
            elif any(str(item).endswith('/hash.sh') for item in command):
                output = 'invalid' if bad_hash else HASH
            elif 'curl' in command:
                options = dict((line.split(' = ', 1)[0], json.loads(line.split(' = ', 1)[1]))
                               for line in kwargs['input'].splitlines())
                endpoint = options['url'].split(':9200', 1)[1]
                if endpoint == transport:
                    return subprocess.CompletedProcess(command, 7, '', 'synthetic failure')
                status, body = 200, {}
                if options['request'] == 'GET' and endpoint in ENDPOINTS:
                    status = (statuses or {}).get(endpoint, 404)
                elif endpoint.endswith('/authinfo'):
                    user = options['user']
                    if user == 'kibanaserver:kibanaserver':
                        status = 401
                    else:
                        role = {'admin': 'all_access', 'kibanaserver': 'kibana_server',
                                'twl_ingest': 'twl_cowrie_ingest'}[user.split(':')[0]]
                        body = {'roles': [role]}
                elif endpoint.endswith('/api/roles'):
                    status = 403
                output = json.dumps(body) + '\n' + str(status)
            else:
                if any(str(item).endswith('/securityadmin.sh') for item in command):
                    live['kibanaserver']['hash'] = HASH
                output = ''
            return subprocess.CompletedProcess(command, 0, output, '')

        error = None
        with patch('pathlib.Path.read_text', read), \
             patch('pathlib.Path.mkdir'), patch('os.open', return_value=123), \
             patch('os.fdopen', side_effect=lambda *a, **k: io.StringIO()), \
             patch('subprocess.run', side_effect=run), \
             patch('sys.argv', ['bootstrap', mode]), patch('sys.stdout', new_callable=io.StringIO):
            try:
                exec(compile(SOURCES[name], str(ROOT / 'scripts' / f'bootstrap_{name}.py'),
                             'exec', optimize=optimize),
                     {'__file__': str(ROOT / 'scripts' / f'bootstrap_{name}.py'),
                      '__name__': '__main__'})
            except SystemExit as exc:
                error = str(exc)
        return error, calls, queries

    def assert_no_remote_writes(self, calls):
        for command, kwargs in calls:
            self.assertNotIn('sh', command)
            self.assertFalse(any(str(item).endswith('/securityadmin.sh') for item in command))
            self.assertNotIn('"PUT"', (kwargs.get('input') or ''))

    def test_ingestion_preflight_refuses_existing_and_failed_queries(self):
        for optimize in (0, 1, 2):
            for endpoint in ENDPOINTS:
                for status in (200, 401, 403, 500, 302):
                    with self.subTest(optimize=optimize, endpoint=endpoint, status=status):
                        error, calls, _ = self.execute('ingestion', optimize,
                                                      statuses={endpoint: status})
                        self.assertIsNotNone(error)
                        self.assert_no_remote_writes(calls)
                error, calls, _ = self.execute('ingestion', optimize, transport=endpoint)
                self.assertIsNotNone(error)
                self.assert_no_remote_writes(calls)

    def test_ingestion_success_checks_every_resource_before_put(self):
        for optimize in (0, 1, 2):
            error, calls, _ = self.execute('ingestion', optimize)
            self.assertIsNone(error)
            configs = [kwargs['input'] for _, kwargs in calls]
            first_put = next(i for i, value in enumerate(configs) if '"PUT"' in value)
            for endpoint in ENDPOINTS:
                self.assertTrue(any(endpoint in value and '"GET"' in value
                                    for value in configs[:first_put]))
            self.assertEqual(sum('"PUT"' in value for value in configs), 3)

    def test_check_only_never_writes_or_runs_creation_preflight(self):
        error, calls, _ = self.execute('ingestion', mode='--check-only')
        self.assertIsNone(error)
        self.assert_no_remote_writes(calls)
        for _, kwargs in calls:
            for endpoint in ENDPOINTS:
                self.assertNotIn(endpoint, kwargs['input'])

    def test_dashboards_changed_configuration_blocks_application(self):
        for optimize in (0, 1, 2):
            error, calls, queries = self.execute('dashboards_user', optimize, post_mismatch=True)
            self.assertIn('changed during preparation', error)
            self.assertEqual(queries, 2)
            self.assert_no_remote_writes(calls)

    def test_dashboards_invalid_state_blocks_application(self):
        invalid = []
        for key in ('admin', 'kibanaserver', '_meta'):
            value = copy.deepcopy(USERS)
            del value[key]
            invalid.append(value)
        value = copy.deepcopy(USERS)
        value['twl_ingest'] = {}
        invalid.append(value)
        value = copy.deepcopy(USERS)
        value['_meta']['config_version'] = 1
        invalid.append(value)
        value = copy.deepcopy(USERS)
        value['kibanaserver']['reserved'] = False
        invalid.append(value)
        for optimize in (0, 1, 2):
            for users in invalid:
                error, calls, _ = self.execute('dashboards_user', optimize, users=users)
                self.assertIsNotNone(error)
                self.assert_no_remote_writes(calls)
            for extra in ({'bad_hash': True}, {'credentials': 'OPENSEARCH_USERNAME=wrong\n'},
                          {'credentials': 'OPENSEARCH_USERNAME=kibanaserver\nOPENSEARCH_PASSWORD=short\n'}):
                error, calls, _ = self.execute('dashboards_user', optimize, **extra)
                self.assertIsNotNone(error)
                self.assert_no_remote_writes(calls)

    def test_dashboards_post_application_mismatch_is_reported(self):
        for optimize in (0, 1, 2):
            error, _, queries = self.execute('dashboards_user', optimize, final_mismatch=True)
            self.assertEqual(error, 'Post-application configuration mismatch')
            self.assertEqual(queries, 3)

    def test_dashboards_success_keeps_post_application_query(self):
        for optimize in (0, 1, 2):
            error, calls, queries = self.execute('dashboards_user', optimize)
            self.assertIsNone(error)
            self.assertEqual(queries, 3)
            self.assertEqual(sum(any(str(item).endswith('/securityadmin.sh') for item in command)
                                 for command, _ in calls), 1)


if __name__ == '__main__':
    unittest.main()
