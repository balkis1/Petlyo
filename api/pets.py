import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'db'))

import json
from urllib.parse import urlparse, parse_qs
from http.server import BaseHTTPRequestHandler

from db import insert_pet, list_pets


class handler(BaseHTTPRequestHandler):

    def do_OPTIONS(self):
        self.send_response(200)
        self._cors()
        self.end_headers()

    def do_GET(self):
        query = parse_qs(urlparse(self.path).query)
        email = (query.get('email') or [''])[0]

        try:
            self._respond(200, list_pets(email))
        except Exception as e:
            self._respond(500, {'error': str(e)})

    def do_POST(self):
        length = int(self.headers.get('Content-Length', 0))
        body   = json.loads(self.rfile.read(length))

        row = {
            'owner_email': body.get('owner_email', ''),
            'pet_name':    body.get('pet_name', ''),
            'species':     body.get('species', ''),
            'breed':       body.get('breed', ''),
            'notes':       body.get('notes', ''),
        }

        try:
            pet_id = insert_pet(row)
            self._respond(200, {'id': pet_id})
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
