// Staging only. The caller pins the reviewer key and the exact current decision
// digest from trusted configuration, never from a forecast or its envelope.
import {publication} from './publication_gate.mjs';

const hex = bytes => Array.from(new Uint8Array(bytes),
  x => x.toString(16).padStart(2,'0')).join('');

// A newer trusted decision permanently retires the previous view for this node.
const owners = new WeakMap();

export function releasePreview(output, trust) {
  const key = trust?.key, digest = trust?.digest;
  const signal = trust?.signal;
  owners.get(output)?.();
  let sequence = 0, timer, retired = false;
  function retire() {
    if (retired) return;
    clear();
    retired = true;
    owners.delete(output);
    signal?.removeEventListener('abort',retire);
  }
  owners.set(output,retire);
  clear();
  if (signal?.aborted) retire();
  else signal?.addEventListener('abort',retire,{once:true});
  function clear() {
    if (retired) return;
    ++sequence;
    clearTimeout(timer);
    output.replaceChildren();
    output.hidden = true;
  }
  async function show(raw, envelope) {
    if (retired || signal?.aborted) return false;
    clear();
    const ticket = sequence;
    try {
      const payload = envelope?.payload;
      if (!key || key.algorithm.name !== 'ECDSA' || key.algorithm.namedCurve !== 'P-256' || typeof payload !== 'string')
        return false;
      const signature = new Uint8Array(envelope.signature).slice();
      const bytes = new TextEncoder().encode(payload);
      if (hex(await crypto.subtle.digest('SHA-256', bytes)) !== digest ||
          !await crypto.subtle.verify({name:'ECDSA',hash:'SHA-256'}, key, signature, bytes))
        return false;
      const record = JSON.parse(payload);
      if (record.scope !== 'guyweather/phase1/preview-v1' ||
          !Array.isArray(record.rows) || record.rows.length !== 1) return false;
      const [row] = publication(raw, record.rows, record.approvals).derived;
      if (!row || typeof row.variable !== 'string' ||
          !['location','variable','valid_at','issued_at','unit'].every(k => raw[k] === row[k]) ||
          !Number.isFinite(raw.value) || record.raw_value !== raw.value) return false;
      const now = Date.now(), start = Date.parse(row.issued_at);
      const until = Math.min(record.expires, start + 6*3600000, Date.parse(row.valid_at));
      if (!Number.isSafeInteger(record.expires) || start > now || now >= until ||
          retired || signal?.aborted || ticket !== sequence) return false;
      output.textContent = [row.location, row.valid_at, row.variable,
        'GFS ' + raw.value + ' ' + row.unit,
        'Research preview ' + row.value + ' ' + row.unit].join(' · ');
      output.hidden = false;
      timer = setTimeout(clear, until-now);
      return true;
    } catch {
      return false;
    }
  }
  return {show, clear};
}
