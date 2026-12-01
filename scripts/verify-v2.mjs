import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { abi } from 'genlayer-js';
import { reader, read, verify } from './studionet.mjs';

const file = path => readFile(new URL('../' + path, import.meta.url));
const data = JSON.parse(await file('EVIDENCE_V2.json'));
const lint = JSON.parse(await file('LINT_V2.json'));
const source = await file('contracts/zone_switch_v2.py');
assert.equal(data.chainId, 61999);
assert.equal(Number(await reader.request({ method: 'eth_chainId' })), data.chainId);
assert.equal(data.source.path, 'contracts/zone_switch_v2.py');
assert.equal(createHash('sha256').update(source).digest('hex'), data.source.sha256);
assert.equal(await reader.getContractCode(data.address), source.toString('utf8'));
assert.ok(lint.ok && lint.lint.ok && lint.validate.ok);
const rows = new Map(data.history.map(row => [row.id, row]));
const expectedNames = [
  'deploy', 'stage1', 'verify1', 'stage2', 'verify2', 'stage3', 'verify3',
  'stage4', 'verify4', 'stage5', 'unauthorized', 'cancel5', 'replayed', 'stale',
];
assert.deepEqual(Object.keys(data.transactions), expectedNames);
const observedTransactions = await Promise.all(Object.entries(data.transactions).map(async ([name, stored]) => {
  const observed = await verify(stored.hash, stored.error);
  assert.deepEqual(observed, stored, name);
  const tx = await reader.getTransaction({ hash: stored.hash });
  assert.equal(tx.data?.contract_address ?? tx.to_address, data.address, name);
  const actedOnPlan = /^(stage|verify|cancel)(\d+)$/.exec(name);
  if (actedOnPlan) {
    const [, method, id] = actedOnPlan;
    const row = rows.get(Number(id));
    assert.equal(observed.from.toLowerCase(), (method === 'stage' ? row.actor : row.resolved_by).toLowerCase(), name);
    if (method === 'verify') {
      const leader = tx.consensus_data.leader_receipt.find(item => item.mode === 'leader');
      const outputs = Object.values(leader.eq_outputs ?? {});
      assert.equal(outputs.length, 1, name);
      const encoded = Buffer.from(typeof outputs[0] === 'string' ? outputs[0] : outputs[0].raw, 'base64');
      assert.equal(encoded[0], 0, name);
      assert.deepEqual(JSON.parse(abi.calldata.decode(encoded.subarray(1))), row.checks, name);
      assert.equal(observed.consensus, 'MAJORITY_AGREE', name);
    }
  }
  return observed;
}));
assert.equal(observedTransactions.filter(row => row.execution === 'ERROR').length, 3);
assert.equal(new Set(observedTransactions.map(row => row.hash)).size, expectedNames.length);
assert.deepEqual(await read(data.address, 'route'), data.final);
assert.deepEqual(await read(data.address, 'history', [0]), data.history);
const business = data.history.map(row => [row.decision, row.checks.https, row.revision]);
assert.deepEqual(business, [
  ['CANCELLED', undefined, 2], ['SWITCHED', 'MATCH', 2], ['BLOCKED', 'DNS_BLOCKED', 1],
  ['BLOCKED', 'MISMATCH', 1], ['SWITCHED', 'MATCH', 1],
]);
assert.equal(rows.get(2).active, rows.get(1).active);
assert.equal(rows.get(3).active, rows.get(1).active);
assert.equal(data.final.pending_id, 0);
assert.equal(data.final.hostname, rows.get(4).candidate);
assert.equal(data.final.release_digest, rows.get(4).expected_digest);
console.log('Verified V2 deployed bytes, lint record, fourteen distinct finalized receipts, consensus and finalized state.');
