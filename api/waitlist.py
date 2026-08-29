import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'db'))

import json
from http.server import BaseHTTPRequestHandler

from db import waitlist_email_exists, insert_waitlist_email, count_waitlist

BASE_COUNT = 47


class handler(BaseHTTPRequestHandler):

    def do_OPTIONS(self):
        self.send_response(200)
        self._cors()
        self.end_headers()

    def do_GET(self):
        try:
            self._respond(200, {'total': count_waitlist() + BASE_COUNT})
        except Exception:
            self._respond(200, {'total': BASE_COUNT})

    def do_POST(self):
        length = int(self.headers.get('Content-Length', 0))
        body   = json.loads(self.rfile.read(length))
        email  = body.get('email', '').strip()

        if not email:
            self._respond(400, {'error': 'email required'})
            return

        try:
            if waitlist_email_exists(email):
                self._respond(200, {'status': 'already_on_list', 'total': count_waitlist() + BASE_COUNT})
                return

            insert_waitlist_email(email)
            self._respond(200, {'status': 'added', 'total': count_waitlist() + BASE_COUNT})
        except Exception as exc:
            self._respond(500, {'error': str(exc)})

    def _respond(self, code, data):
        payload = json.dumps(data).encode()
        self.send_response(code)
        self._cors()
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _cors(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
