"""Local unit tests for policy and transitions. The signed suite covers actual consensus."""
from hashlib import sha256
import json
import importlib.util
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from test_resolvers import sdk
import unittest

spec = importlib.util.spec_from_file_location(
    "zone_switch_v2", Path(__file__).resolve().parents[1] / "contracts/zone_switch_v2.py"
)
v2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v2)


class ReleasePlanTests(unittest.TestCase):
    def setUp(self):
        self.message = SimpleNamespace(sender_address="owner")
        self.patch = patch.multiple(
            sdk.gl, create=True, message=self.message, message_raw={"datetime": "2026-12-01"},
            vm=SimpleNamespace(UserError=ValueError),
            eq_principle=SimpleNamespace(strict_eq=lambda read: read()),
        )
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.directory = v2.ZoneSwitchV2("Release directory")
        self.directory.plans = {}
        self.digest = sha256(b"release 42").hexdigest()

    def stage(self, revision=0):
        return json.loads(self.directory.stage("www.example.com", "/release.txt", self.digest, revision))

    def check(self, google, cloudflare, status, body):
        with patch.object(v2, "observe", return_value=json.dumps({"google": google, "cloudflare": cloudflare})):
            with patch.object(sdk.gl, "nondet", create=True) as nondet:
                nondet.web.request.return_value = SimpleNamespace(status=status, body=body)
                result = json.loads(v2.check_candidate("www.example.com", "/release.txt", self.digest))
                if google != "AUTHENTICATED" or cloudflare != "AUTHENTICATED":
                    nondet.web.request.assert_not_called()
                return result["https"]

    def test_probe_checks_dns_then_https_and_exact_digest(self):
        good = "AUTHENTICATED"
        for google, cloudflare, status, body, expected in (
            ("SERVFAIL", good, 200, b"release 42", "DNS_BLOCKED"),
            (good, "SERVFAIL", 200, b"release 42", "DNS_BLOCKED"),
            (good, good, 301, b"release 42", "HTTP_301"),
            (good, good, 200, b"", "INVALID_MARKER"),
            (good, good, 200, b"a" * 8193, "INVALID_MARKER"),
            (good, good, 200, b"release 42\n", "MISMATCH"),
            (good, good, 200, b"release 42", "MATCH"),
        ):
            self.assertEqual(self.check(google, cloudflare, status, body), expected)
    def test_observer_can_resolve_but_cannot_cancel_and_old_ids_stay_closed(self):
        self.assertEqual(self.stage()["decision"], "PENDING")
        self.message.sender_address = "observer"
        with self.assertRaisesRegex(ValueError, "Only the route maintainer"):
            self.directory.cancel(1)
        with patch.object(v2, "check_candidate", return_value='{"https":"MATCH"}'):
            result = json.loads(self.directory.verify_plan(1))
        self.assertEqual((result["decision"], result["resolved_by"]), ("SWITCHED", "observer"))
        self.message.sender_address = "owner"
        self.stage(revision=1)
        with self.assertRaisesRegex(ValueError, "Plan is not pending"):
            self.directory.verify_plan(1)
        with self.assertRaisesRegex(ValueError, "pending plan"):
            self.stage(revision=1)

    def test_bad_paths_never_create_plans(self):
        for path in ("//other.net/release.txt", "/../release.txt", "/release.txt?k=1", "/a%2Fb"):
            with self.assertRaisesRegex(ValueError, "marker path"):
                self.directory.stage("www.example.com", path, self.digest, 0)
        self.assertEqual(self.directory.count, 0)
