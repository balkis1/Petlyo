import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'db'))

import json
from urllib.parse import urlparse, parse_qs
from http.server import BaseHTTPRequestHandler

from db import insert_message, list_messages


class handler(BaseHTTPRequestHandler):

    def do_OPTIONS(self):
        self.send_response(200)
        self._cors()
        self.end_headers()

    def do_GET(self):
        query      = parse_qs(urlparse(self.path).query)
        booking_id = (query.get('booking_id') or [''])[0]

        try:
            self._respond(200, list_messages(int(booking_id)))
        except Exception as e:
            self._respond(500, {'error': str(e)})

    def do_POST(self):
        length = int(self.headers.get('Content-Length', 0))
        body   = json.loads(self.rfile.read(length))

        row = {
            'booking_id':   body.get('booking_id'),
            'sender_email': body.get('sender_email', ''),
            'content':      body.get('content', ''),
        }

        try:
            insert_message(row)
            self._respond(200, {'status': 'sent'})
        except Exception as e:
            self._respond(500, {'error': str(e)})

    def _respond(self, code, data):
        payload = json.dumps(data, default=str).encode()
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
