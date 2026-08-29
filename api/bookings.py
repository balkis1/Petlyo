import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'db'))

import json
from urllib.parse import urlparse, parse_qs
from http.server import BaseHTTPRequestHandler

from db import (
    get_sitter, insert_booking,
    list_bookings_for_owner, list_bookings_for_sitter, update_booking_status,
)


class handler(BaseHTTPRequestHandler):

    def do_OPTIONS(self):
        self.send_response(200)
        self._cors()
        self.end_headers()

    def do_GET(self):
        query = parse_qs(urlparse(self.path).query)
        email = (query.get('email') or [''])[0]
        role  = (query.get('role') or ['owner'])[0]

        try:
            if role == 'sitter':
                self._respond(200, list_bookings_for_sitter(email))
            else:
                self._respond(200, list_bookings_for_owner(email))
        except Exception as e:
            self._respond(500, {'error': str(e)})

    def do_POST(self):
        length = int(self.headers.get('Content-Length', 0))
        body   = json.loads(self.rfile.read(length))

        try:
            action     = body.get('action', '')
            booking_id = body.get('booking_id')

            if action and booking_id:
                status = 'accepted' if action == 'accept' else 'declined'
                update_booking_status(booking_id, status)
                self._respond(200, {'status': status})
                return

            sitter = get_sitter(body.get('sitter_id'))
            if not sitter:
                self._respond(404, {'error': 'Sitter not found'})
                return

            row = {
                'owner_email':  body.get('owner_email', ''),
                'sitter_id':    body.get('sitter_id'),
                'sitter_email': sitter['email'],
                'pet_id':       body.get('pet_id'),
                'start_date':   body.get('start_date'),
                'end_date':     body.get('end_date'),
                'note':         body.get('note', ''),
            }
            new_id = insert_booking(row)
            self._respond(200, {'id': new_id, 'status': 'pending'})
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
