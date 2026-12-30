import base64
import unittest
from unittest.mock import patch

from rescue_os import remote


class Export(unittest.TestCase):
    def test_only_private(self):
        self.assertEqual(remote.private_ip("192.168.1.5"),"192.168.1.5")
        for ip in ("0.0.0.0","127.0.0.1","::1","172.32.1.1","8.8.8.8"):
            with self.assertRaises(ValueError):
                remote.private_ip(ip)

    def test_key_parser(self):
        raw=b"\0\0\0\x0bssh-ed25519\0\0\0 "+bytes(32)
        key="ssh-ed25519 "+base64.b64encode(raw).decode()
        self.assertEqual(remote.public_key(key+" comment"),key)
        for value in ("", "ssh-rsa example","command=no "+key,"ssh-ed25519 !!!!"):
            with self.assertRaises(ValueError):
                remote.public_key(value)

    def test_gateway_refused(self):
        with patch("builtins.input",side_effect=["10.0.0.3","10.0.1.4"]),patch.object(
            remote.subprocess,"check_output",return_value=b'[{"gateway":"10.0.0.1","prefsrc":"10.0.0.3"}]'
        ),patch.object(remote.socket,"socket") as sock:
            with self.assertRaises(ValueError):
                remote.manual(b"{}",lambda _:None)
            sock.assert_not_called()

    def test_cancel_before_listen(self):
        events=[]
        with patch("builtins.input",side_effect=["10.0.0.3","10.0.0.4","sample",""]),patch.object(
            remote.subprocess,"check_output",return_value=b'[{"prefsrc":"10.0.0.3"}]'
        ),patch.object(remote,"public_key",return_value="fixture"),patch.object(remote.socket,"socket") as sock:
            remote.manual(b"{}",events.append)
            sock.assert_not_called()
            self.assertEqual(events,["cancelado"])
