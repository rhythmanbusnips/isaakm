# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""Private, non-relaying SMTP inbox for the loopback showcase. Never store a message or log a URL."""
import base64
import binascii
import hashlib
import json
import logging
import re
import threading
import time
from email import policy
from email.parser import BytesParser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit

ORIGIN = 'http://localhost:28180'
ACTION = '/realms/esep/login-actions/action-token'
CLIENT = 'esep-platform-web'
DELIVERIES = {}
LOCK = threading.Lock()


def expire():
    now = time.monotonic()
    for slot, (until, _) in list(DELIVERIES.items()):
        if until <= now:
            del DELIVERIES[slot]


def mailbox(link, recipient):
    """Route only the local verification flow. Keycloak itself validates and consumes the signed link."""
    if not link.startswith(ORIGIN + ACTION + '?') or any(c.isspace() for c in link):
        return None
    try:
        query = parse_qs(urlsplit(link).query, max_num_fields=12)
        if query.get('client_id') != [CLIENT]:
            return None
        key, = query['key']
        _, payload, _ = key.split('.')
        claims = json.loads(base64.urlsafe_b64decode(payload + '=' * (-len(payload) % 4)))
        if not isinstance(claims, dict) or claims.get('typ') != 'verify-email':
            return None
        if claims.get('iss') != ORIGIN + '/realms/esep' or claims.get('azp') != CLIENT:
            return None
        if claims['eml'].casefold() != recipient.casefold():
            return None
        # Match Keycloak 26.8 AuthenticationSessionBean + AuthenticationSessionCompoundId.
        # These fields are used only for routing and aren't accepted as proof of email ownership.
        root, tab, client = claims['asid'].split('.')
        if not root or not tab or not client or query.get('tab_id') != [tab]:
            return None
        session_hash = base64.b64encode(hashlib.sha384(root.encode()).digest())
        return hashlib.sha256(session_hash + b':' + tab.encode()).hexdigest()
    except (KeyError, ValueError, AttributeError, TypeError, binascii.Error, RecursionError):
        return None


class Inbox:
    async def handle_RCPT(self, server, session, envelope, address, rcpt_options):
        if envelope.rcpt_tos or not re.fullmatch(r'[^@\s]+@[^@\s]+', address) or len(address) > 255:
            return '550 One demo recipient required'
        envelope.rcpt_tos.append(address)
        return '250 OK'

    async def handle_DATA(self, server, session, envelope):
        message = BytesParser(policy=policy.default).parsebytes(envelope.content)
        body = message.get_body(preferencelist=('plain',))
        if body:
            for line in body.get_content().splitlines():
                link = line.strip()
                slot = mailbox(link, envelope.rcpt_tos[0])
                if slot:
                    with LOCK:
                        expire()
                        if len(DELIVERIES) >= 128 and slot not in DELIVERIES:
                            return '452 Retry later'
                        DELIVERIES[slot] = (time.monotonic()+300, link)
                    return '250 OK'
        return '550 Only ESEP verification mail is accepted'


class Verification(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        if self.path != '/_demo/verification' or self.headers.get('Origin') != ORIGIN:
            return self.send_error(403)
        if self.headers.get('Content-Length') != '64':
            return self.send_error(400)
        proof = self.rfile.read(64)
        if not re.fullmatch(b'[a-f0-9]{64}', proof):
            return self.send_error(400)
        with LOCK:
            expire()
            item = DELIVERIES.pop(proof.decode(), None)
        result = item[1].encode() if item else b''
        self.send_response(200 if item else 204)
        self.send_header('Access-Control-Allow-Origin', ORIGIN)
        self.send_header('Content-Type', 'text/plain')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(result)))
        self.end_headers()
        self.wfile.write(result)


if __name__ == '__main__':
    from aiosmtpd.controller import Controller

    logging.disable(logging.CRITICAL)
    smtp = Controller(Inbox(), hostname='0.0.0.0', port=1025, data_size_limit=131072)
    smtp.start()
    try:
        with HTTPServer(('0.0.0.0', 8025), Verification) as server:
            server.serve_forever()
    finally:
        smtp.stop()
