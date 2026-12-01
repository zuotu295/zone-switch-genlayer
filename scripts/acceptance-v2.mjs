import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';
import { makeDeployment, read, reader, signer, submit } from './studionet.mjs';

assert.equal(Number(await reader.request({ method: 'eth_chainId' })), 61999);
const contract = 'contracts/zone_switch_v2.py';
const source = new URL('../' + contract, import.meta.url);
const lint = JSON.parse(await readFile(new URL('../LINT_V2.json', import.meta.url), 'utf8'));
assert.ok(lint.ok && lint.lint.ok && lint.validate.ok);
const owner = await signer(process.env.STUDIONET_PRIVATE_KEY);
const observer = await signer();
const path = '/robots.txt';
const ietf = 'www.ietf.org';
const cloudflare = 'www.cloudflare.com';
const ietfDigest = 'ab0325f3171f1f1e6e221b92ec6c86909ea782804d5cf35f1802542cd78ef377';
const cloudflareDigest = 'c6e360cc6e931ea35c33ae917ff9e2194eb55f79f68e949ec54bcd4533324d98';
const wrongDigest = '0'.repeat(64);
const { address, evidence } = await makeDeployment(owner, source, ['ZoneSwitch staged release demonstration'], 'ZoneSwitch V2');
console.error('V2 contract', address);
const transactions = { deploy: evidence };
const route = () => read(address, 'route');
const plan = (id) => read(address, 'plan', [id]);
const send = async (key, client, method, args, error) => {
  transactions[key] = await submit(client, address, method, args, key, error);
};
const stage = async (id, candidate, digest, revision) => {
  await send('stage' + id, owner, 'stage', [candidate, path, digest, revision]);
  const staged = await route();
  assert.equal(staged.pending_id, id);
  assert.equal(staged.revision, revision);
  assert.equal((await plan(id)).decision, 'PENDING');
};
const run = async (id, decision, https, active, revision) => {
  await send('verify' + id, observer, 'verify_plan', [id]);
  const completed = await plan(id);
  assert.equal(completed.decision, decision);
  assert.equal(completed.checks.https, https);
  assert.equal(completed.resolved_by.toLowerCase(), observer.account.address.toLowerCase());
  const state = await route();
  assert.equal(state.hostname, active);
  assert.equal(state.revision, revision);
  assert.equal(state.pending_id, 0);
};
const scenarios = [
  [1, ietf, ietfDigest, 0, 'SWITCHED', 'MATCH', ietf, 1],
  [2, cloudflare, wrongDigest, 1, 'BLOCKED', 'MISMATCH', ietf, 1],
  [3, 'dnssec-failed.org', wrongDigest, 1, 'BLOCKED', 'DNS_BLOCKED', ietf, 1],
  [4, cloudflare, cloudflareDigest, 1, 'SWITCHED', 'MATCH', cloudflare, 2],
];
for (const [id, candidate, digest, revision, decision, https, active, next] of scenarios) {
  await stage(id, candidate, digest, revision);
  await run(id, decision, https, active, next);
}
await stage(5, ietf, ietfDigest, 2);
await send('unauthorized', observer, 'cancel', [5], /Only the route maintainer/);
await send('cancel5', owner, 'cancel', [5]);
assert.equal((await plan(5)).decision, 'CANCELLED');
await send('replayed', observer, 'verify_plan', [5], /Plan is not pending/);
await send('stale', owner, 'stage', [ietf, path, ietfDigest, 1], /Active revision changed/);
const final = await route();
assert.equal(final.release_digest, cloudflareDigest);
assert.equal(final.revision, 2);
assert.equal(final.count, 5);
assert.equal(final.pending_id, 0);
const history = await read(address, 'history', [0]);
assert.deepEqual(history.map(row => row.decision), ['CANCELLED', 'SWITCHED', 'BLOCKED', 'BLOCKED', 'SWITCHED']);
const report = {
  chainId: 61999, address,
  source: { path: contract, sha256: createHash('sha256').update(await readFile(source)).digest('hex') },
  transactions, history, final,
};
await writeFile(process.env.ZONESWITCH_EVIDENCE_PATH || '/tmp/zoneswitch-v2-evidence.json', JSON.stringify(report, null, 2) + '\n', { flag: 'wx' });
