# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

from hashlib import sha256
import json
import re
from genlayer import Address, TreeMap, gl, u256

DOMAIN = re.compile(r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}")
RESOLVERS = (
    ("google", "https://dns.google/resolve?name="),
    ("cloudflare", "https://cloudflare-dns.com/dns-query?name="),
)


def classify(data, hostname):
    question = data.get("Question")
    if not isinstance(question, list) or len(question) != 1:
        return "UNAVAILABLE"
    if question[0]["name"].rstrip(".").lower() != hostname or question[0]["type"] != 1:
        return "UNAVAILABLE"
    status = data.get("Status")
    if status == 2:
        return "SERVFAIL"
    if status == 3:
        return "NOT_FOUND"
    if status != 0 or data.get("CD") is True or data.get("TC") is True:
        return "UNAVAILABLE"
    has_address = any(row.get("type") == 1 and row.get("name", "").rstrip(".").lower() == hostname
                      for row in data.get("Answer", []))
    if not has_address:
        return "NO_DIRECT_A"
    return "AUTHENTICATED" if data.get("AD") is True else "UNAUTHENTICATED"


def observe(hostname):
    verdicts = {}
    for name, endpoint in RESOLVERS:
        try:
            # Cloudflare requires JSON content negotiation for its DNS-over-HTTPS endpoint.
            response = gl.nondet.web.request(endpoint + hostname + "&type=A", method="GET",
                                             headers={"Accept": "application/dns-json"})
            verdicts[name] = classify(json.loads(response.body.decode("utf-8")), hostname)
        except Exception:
            verdicts[name] = "UNAVAILABLE"
    return json.dumps(verdicts, sort_keys=True, separators=(",", ":"))


MARKER_PATH = re.compile(r"/(?:[a-zA-Z0-9_-]+/)*(?:[a-zA-Z0-9_-]+\.)*[a-zA-Z0-9_-]+")
DIGEST = re.compile(r"[0-9a-f]{64}")
MAX_MARKER_BYTES = 8192


def check_candidate(hostname, path, expected_digest):
    checks = json.loads(observe(hostname))
    checks["https"] = "DNS_BLOCKED"
    checks["observed_digest"] = ""
    if all(checks[name] == "AUTHENTICATED" for name, _ in RESOLVERS):
        try:
            response = gl.nondet.web.request("https://" + hostname + path, method="GET")
            if response.status != 200:
                checks["https"] = "HTTP_" + str(response.status)
            elif not response.body or len(response.body) > MAX_MARKER_BYTES:
                checks["https"] = "INVALID_MARKER"
            else:
                digest = sha256(response.body).hexdigest()
                checks["observed_digest"] = digest
                checks["https"] = "MATCH" if digest == expected_digest else "MISMATCH"
        except Exception:
            checks["https"] = "UNAVAILABLE"
    return json.dumps(checks, sort_keys=True, separators=(",", ":"))


class ZoneSwitchV2(gl.Contract):
    owner: Address
    title: str
    hostname: str
    release_digest: str
    revision: u256
    count: u256
    pending_id: u256
    plans: TreeMap[u256, str]

    def __init__(self, title: str):
        title = title.strip()
        if not 3 <= len(title) <= 64:
            raise gl.vm.UserError("Use a title of 3–64 characters")
        self.owner = gl.message.sender_address
        self.title = title
        self.hostname = ""
        self.release_digest = ""
        self.revision = u256(0)
        self.count = u256(0)
        self.pending_id = u256(0)

    def _require_owner(self):
        if gl.message.sender_address != self.owner:
            raise gl.vm.UserError("Only the route maintainer may manage a plan")

    def _pending(self, plan_id):
        if plan_id == 0 or plan_id != self.pending_id:
            raise gl.vm.UserError("Plan is not pending")
        return json.loads(self.plans[plan_id])

    @gl.public.write
    def stage(self, candidate: str, path: str, expected_digest: str, expected_revision: u256) -> str:
        self._require_owner()
        if expected_revision != self.revision:
            raise gl.vm.UserError("Active revision changed; reload and review")
        if self.pending_id:
            raise gl.vm.UserError("Resolve or cancel the pending plan first")
        if not DOMAIN.fullmatch(candidate):
            raise gl.vm.UserError("Enter a lowercase public hostname")
        if len(path) > 120 or not MARKER_PATH.fullmatch(path):
            raise gl.vm.UserError("Use a relative-to-origin marker path such as /release.txt")
        if not DIGEST.fullmatch(expected_digest):
            raise gl.vm.UserError("Enter a lowercase SHA-256 digest")
        self.count = u256(self.count + 1)
        self.pending_id = self.count
        plan = {
            "id": int(self.count), "actor": str(self.owner), "candidate": candidate,
            "path": path, "expected_digest": expected_digest, "base_revision": int(self.revision),
            "previous": self.hostname, "active": self.hostname, "revision": int(self.revision),
            "decision": "PENDING", "checks": {}, "resolved_by": "",
            "utc": gl.message_raw["datetime"], "resolved_utc": "",
        }
        self.plans[self.count] = json.dumps(plan, separators=(",", ":"))
        return self.plans[self.count]

    def _complete(self, plan_id, plan, decision):
        plan.update(decision=decision, active=self.hostname, revision=int(self.revision),
                    resolved_by=str(gl.message.sender_address), resolved_utc=gl.message_raw["datetime"])
        self.plans[plan_id] = json.dumps(plan, separators=(",", ":"))
        self.pending_id = u256(0)
        return self.plans[plan_id]

    @gl.public.write
    def cancel(self, plan_id: u256) -> str:
        self._require_owner()
        return self._complete(plan_id, self._pending(plan_id), "CANCELLED")

    @gl.public.write
    def verify_plan(self, plan_id: u256) -> str:
        plan = self._pending(plan_id)
        candidate, path, digest = plan["candidate"], plan["path"], plan["expected_digest"]
        def observe_release():
            return check_candidate(candidate, path, digest)

        checks = json.loads(gl.eq_principle.strict_eq(observe_release))
        plan["checks"] = checks
        if checks["https"] == "MATCH":
            self.hostname = candidate
            self.release_digest = digest
            self.revision = u256(self.revision + 1)
            return self._complete(plan_id, plan, "SWITCHED")
        return self._complete(plan_id, plan, "BLOCKED")

    @gl.public.view
    def route(self) -> str:
        return json.dumps({"protocol": 2, "title": self.title, "owner": str(self.owner),
                           "hostname": self.hostname, "revision": int(self.revision),
                           "count": int(self.count), "pending_id": int(self.pending_id),
                           "release_digest": self.release_digest}, separators=(",", ":"))

    @gl.public.view
    def plan(self, plan_id: u256) -> str:
        if plan_id == 0 or plan_id > self.count:
            return "null"
        return self.plans[plan_id]

    @gl.public.view
    def history(self, before: u256) -> str:
        end = int(self.count) if before == 0 else min(int(self.count), int(before) - 1)
        return "[" + ",".join(self.plans[u256(i)] for i in range(end, max(0, end - 12), -1)) + "]"
