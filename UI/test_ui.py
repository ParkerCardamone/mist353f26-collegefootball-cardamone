"""Route and safe-error regression checks; no network or database writes.

Run from the project root: .venv/Scripts/python.exe -m unittest discover -s UI -v
"""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'API'))
import main_api
import pymssql


async def request(path, method='GET', body=None):
    payload = json.dumps(body).encode() if body is not None else b''
    scope = dict(type='http', asgi={'version':'3.0', 'spec_version':'2.4'},
                 http_version='1.1', method=method, scheme='http', path=path,
                 raw_path=path.encode(), query_string=b'', root_path='',
                 headers=[(b'content-type', b'application/json')],
                 server=('localhost',8000), client=('localhost',12345))
    messages = []

    async def receive():
        return {'type':'http.request', 'body':payload, 'more_body':False}

    async def send(message):
        messages.append(message)

    await main_api.app(scope, receive, send)
    status = next(m['status'] for m in messages if m['type'] == 'http.response.start')
    data = b''.join(m.get('body',b'') for m in messages if m['type'] == 'http.response.body')
    return status, data


class InterfaceTests(unittest.IsolatedAsyncioTestCase):
    async def test_home_and_assets_are_served(self):
        for path, expected in [('/',b'FIELDHOUSE'), ('/ui/app.js',b'get_team_schedule'),
                               ('/ui/styles.css',b'@media'), ('/ui/favicon.svg',b'<svg')]:
            with self.subTest(path=path):
                status, body = await request(path)
                self.assertEqual(status,200)
                self.assertIn(expected,body)

    async def test_existing_api_and_documentation_remain_available(self):
        teams = [{'TeamID':1,'UniversityName':'Test University'}]
        with patch.object(main_api,'get_all_teams_by_conference',return_value=teams):
            status, body = await request('/get_all_teams_by_conference')
        self.assertEqual(status,200)
        self.assertEqual(json.loads(body),teams)
        status, body = await request('/openapi.json')
        self.assertEqual(status,200)
        self.assertIn('/make_prediction',json.loads(body)['paths'])

    async def test_database_details_are_not_exposed(self):
        with patch.object(main_api,'get_all_teams_by_conference',side_effect=pymssql.OperationalError(40613,b'private server details')):
            status, body = await request('/get_all_teams_by_conference')
        self.assertEqual(status,503)
        self.assertNotIn(b'private server',body)
        self.assertIn(b'temporarily unavailable',body)

    async def test_duplicate_registration_has_useful_message(self):
        with patch.object(main_api,'register_user',side_effect=pymssql.IntegrityError(2627,b'private constraint')):
            status, body = await request('/register_user','POST',dict(first_name='Test',last_name='Fan',
                app_user_email='test@example.invalid',app_user_password='fixture-password'))
        self.assertEqual(status,409)
        self.assertIn(b'already exists',body)
        self.assertNotIn(b'private constraint',body)


if __name__ == '__main__':
    unittest.main()
