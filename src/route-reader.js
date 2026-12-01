import v1 from '../EVIDENCE.json' with { type: 'json' };
import v2 from '../EVIDENCE_V2.json' with { type: 'json' };

export function publicSnapshot(address) {
  const match = [v1, v2].find(record => record.address.toLowerCase() === address.toLowerCase());
  return match ? { route: match.final, history: match.history } : null;
}

export async function withReadDeadline(read, milliseconds = 12000) {
  let timeout;
  try {
    return await Promise.race([
      read(),
      new Promise((_, reject) => {
        timeout = setTimeout(() => reject(new Error('Studionet read timed out')), milliseconds);
      }),
    ]);
  } finally {
    clearTimeout(timeout);
  }
}
