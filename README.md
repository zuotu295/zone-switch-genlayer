# ZoneSwitch

ZoneSwitch is an on-chain service directory for maintainers who need to switch a public entry point without sending clients to an unready release. V2 links the routing decision to an exact HTTPS release marker as well as authenticated DNS. Clients read the hostname and revision from the latest finalized contract state.

- [Open the public demo](https://zuotu295.github.io/zone-switch-genlayer/)
- [V2 deployment, transactions and readbacks](EVIDENCE_V2.md)
- [V1 workflow](V1.md) · [V1 chain evidence](EVIDENCE.md)

## What's new in V2

| Previous directory | V2 release plans |
| --- | --- |
| Maintainer checks DNS and attempts activation in one transaction | Maintainer stages an immutable plan against the finalized route revision, with a candidate, marker path and expected SHA-256 |
| DNSSEC verdicts determine activation | GenLayer validators independently derive both DNS verdicts and the HTTPS response digest; activation requires both DNS checks and an exact marker match |
| Maintainer submits every change | Anyone can submit verification against an existing plan; only the maintainer may stage or cancel it |
| History shows DNS verdicts and active revision | History adds plan ID, expected and observed digests, both participant addresses, decision times and final active route |

V1 contracts remain accessible by address and in the archive demo. V2 is a separate deployment with its own owner, route and history. Existing V1 clients continue reading their original address until their operators choose a V2 directory.

## Operate a directory

1. Connect a browser wallet using EIP-6963 or create a disposable, faucet-funded test wallet. New directories deploy the V2 contract on Stable Studionet (61999).
2. Publish a small public release marker, such as `/release.txt`, at the candidate origin. Record the SHA-256 of the exact bytes you expect. The marker must be nonempty, at most 8 KiB, and served with HTTP 200. Path segments may contain letters, digits, underscores or hyphens, with dots supported in the final filename. URLs with query strings, fragments or traversal are rejected.
3. As maintainer, stage the hostname, marker path and lowercase hex digest. The plan pins the current route revision. Staging leaves the active route and revision intact.
4. From any connected wallet, verify the pending plan. The maintainer can also cancel. Once the transaction finalizes, inspect the recorded business decision and finalized route. A finalized successful execution can record `BLOCKED`.
5. Clients can use `npm run resolve -- CONTRACT_ADDRESS` to obtain a URL and revision. V2 readers can also use the active `release_digest` from `route()`.

The public demos show a labeled, read-only snapshot from the published chain evidence while live data loads. If Studionet cannot be reached within 12 seconds, retry the live read. Directory changes require a successful live read.

## State and consensus

| Call | Effect |
| --- | --- |
| `stage(candidate, path, expected_digest, expected_revision)` | Owner creates one `PENDING` plan. A stale revision or overlapping plan is rejected. |
| `verify_plan(id)` | Any wallet can request verification. Consensus on a matching observation produces `SWITCHED` and advances the revision. Consensus on a failing observation produces `BLOCKED` and preserves the live route. |
| `cancel(id)` | Owner finalizes a pending plan as `CANCELLED`, preserving the live route. |
| `route()`, `plan(id)`, `history(before)` | Read the active route and expected release digest, one plan or a paginated plan history. |

Validators query Google and Cloudflare DoH for an authenticated direct A record. Only after both pass do they request the HTTPS marker. `gl.eq_principle.strict_eq` compares the normalized resolver verdicts, HTTPS result and observed SHA-256. A disagreement cannot update the active route. An agreed negative observation closes the plan; the maintainer can stage another plan once the underlying issue is resolved. Verification and cancellation race according to transaction order. After either resolves a plan, its ID cannot be used to affect later plans.

This is an observation of DNS and HTTPS at verification time. A marker can be copied or served independently of the rest of the application. Use a release-controlled marker and a digest obtained from your build pipeline. Clients still need their own service availability and endpoint policies. The signed demo uses existing public `robots.txt` files as stable test payloads. They demonstrate byte matching and do not represent releases operated by ZoneSwitch.

## Develop and verify

Node.js 24, Vue 3, Vite and GenLayerJS 2.0.0.

```sh
npm ci
npm test
python -m unittest discover -s tests
npm run build
npm run verify
npm run verify:v2
```

The two verification commands are read-only. They check the original and upgraded chain evidence respectively. `STUDIONET_FAUCET=1 npm run test:studionet:v2` submits new signed transactions to a fresh directory. Set `ZONESWITCH_EVIDENCE_PATH` for a separate report path. Its public test endpoints can change, so confirm their response digests before creating a new evidence run.

Official V2 lint uses the SDK pinned in the contract header.

```sh
python -m pip install genvm-linter==0.11.0
env -u GENVMROOT GENVM_VERSION=v0.2.16 genvm-lint check contracts/zone_switch_v2.py --json
```

[GenVM lint and SDK validation summary](LINT_V2.json)
