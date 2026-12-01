import test from 'node:test';
import assert from 'node:assert/strict';
import { publicSnapshot, withReadDeadline } from '../src/route-reader.js';

test('provides only recorded public snapshots for their exact contract addresses', () => {
  assert.equal(publicSnapshot('0x4d7911dfcf9c3a7b9eb231c11d7a45ef775e702f').route.revision, 2);
  assert.equal(publicSnapshot('0xB4b17deCAF3df51510Aa190eCf7E28Bb269aD82D').history.length, 2);
  assert.equal(publicSnapshot('0x0000000000000000000000000000000000000000'), null);
});

test('bounds a stalled RPC read and passes on successful reads', async () => {
  await assert.rejects(withReadDeadline(() => new Promise(() => {}), 5), /timed out/);
  assert.equal(await withReadDeadline(async () => 'latest-final'), 'latest-final');
});
