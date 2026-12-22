# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""Synthetic routing fixtures. The browser test exercises real Keycloak validation."""
import base64
import hashlib
import json
import time
import unittest
from email.message import EmailMessage
from types import SimpleNamespace
from urllib.parse import urlencode

import inbox

RECIPIENT = 'dana@example.invalid'


def message(tab='tab-a', root='example-session', **changes):
    claims = dict(iss=inbox.ORIGIN + '/realms/esep', azp=inbox.CLIENT, typ='verify-email',
                  asid=root + '.' + tab + '.client', eml=RECIPIENT)
    claims.update(changes)
    body = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip('=')
    query = urlencode(dict(client_id=inbox.CLIENT, tab_id=tab, key='fixture.' + body + '.fixture'))
    return inbox.ORIGIN + inbox.ACTION + '?' + query


class RoutingTests(unittest.IsolatedAsyncioTestCase):
    def tearDown(self):
        inbox.DELIVERIES.clear()

    def test_routes_by_session_and_tab_only(self):
        slot = inbox.mailbox(message(), RECIPIENT)
        session_hash = base64.b64encode(hashlib.sha384(b'example-session').digest())
        self.assertEqual(slot, hashlib.sha256(session_hash + b':tab-a').hexdigest())
        self.assertNotEqual(slot, inbox.mailbox(message(tab='tab-b'), RECIPIENT))
        self.assertNotEqual(slot, inbox.mailbox(message(root='other-session'), RECIPIENT))

    def test_rejects_wrong_recipient_flow_and_malformed_links(self):
        for link in (message(eml='other@example.invalid'), message(typ='reset-credentials'),
                     message(azp='other'), message(iss='https://example.invalid'), message(asid=None),
                     message(asid='x.wrong.client'), message().replace('28180', '28181'),
                     message().replace('tab_id=tab-a', 'tab_id=tab-b'),
                     message() + '&key=duplicate', inbox.ORIGIN + inbox.ACTION + '?key=invalid'):
            with self.subTest(link=link):
                self.assertIsNone(inbox.mailbox(link, RECIPIENT))

    async def test_delivery_is_private_bounded_and_expires(self):
        smtp = inbox.Inbox()
        envelope = SimpleNamespace(rcpt_tos=[])
        self.assertTrue((await smtp.handle_RCPT(None, None, envelope, RECIPIENT, [])).startswith('250'))
        self.assertTrue((await smtp.handle_RCPT(None, None, envelope, 'other@example.invalid', [])).startswith('550'))
        mail = EmailMessage()
        mail.set_content(message())
        envelope.content = mail.as_bytes()
        self.assertTrue((await smtp.handle_DATA(None, None, envelope)).startswith('250'))
        slot = inbox.mailbox(message(), RECIPIENT)
        self.assertEqual(set(inbox.DELIVERIES), {slot})
        deadline, link = inbox.DELIVERIES[slot]
        self.assertEqual(link, message())
        self.assertTrue(0 < deadline - time.monotonic() <= 300)
        inbox.DELIVERIES[slot] = (time.monotonic() - 1, link)
        inbox.expire()
        self.assertEqual(inbox.DELIVERIES, {})
