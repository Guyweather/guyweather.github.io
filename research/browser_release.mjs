// Browser-only test. Private keys exist only in this fixture's memory.
import {releasePreview} from './release_preview.mjs';

export async function exercise() {
  const table = document.querySelector('#rows');
  const before = table.innerHTML;
  const output = document.createElement('output');
  table.closest('table').after(output);
  const generate = () => crypto.subtle.generateKey({name:'ECDSA',namedCurve:'P-256'},false,['sign','verify']);
  const reviewer = await generate(), other = await generate();
  const now = Date.now();
  const raw = {location:'Lethem',variable:'temperature_2m',unit:'°C',
    issued_at:new Date(now).toISOString(),valid_at:new Date(now+3*3600000).toISOString(),
    value:Number(table.rows[5].cells[1].textContent)};
  if (table.rows[5].cells[0].textContent !== '15:00' ||
      !document.querySelector('#status').textContent.startsWith('Lethem · Retrieved'))
    throw Error('wrong Guyana fixture');
  const row = {...raw,value:26.5,model_version:'fixture-v1',lead_day:1};
  const approval = {...row,approved:true,evidence:'fixture-only'};
  const base = {scope:'guyweather/phase1/preview-v1',expires:now+3600000,
    rows:[row],raw_value:raw.value,approvals:[approval]};
  async function seal(record, signer=reviewer) {
    const payload = JSON.stringify(record);
    const bytes = new TextEncoder().encode(payload);
    const digest = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),
       x=>x.toString(16).padStart(2,'0')).join('');
    const signature = await crypto.subtle.sign({name:'ECDSA',hash:'SHA-256'},signer.privateKey,bytes);
    return {trust:{key:reviewer.publicKey,digest}, envelope:{payload,signature}};
  }
  const {trust,envelope} = await seal(base);
  const view = releasePreview(output,trust);
  function check(ok, label) {
    if (!ok || table.innerHTML !== before) throw Error(label);
  }
  check(await view.show(raw,envelope) && !output.hidden &&
    output.textContent.includes('Research preview 26.5 °C'),'signed control');
  const mutable = {...envelope};
  const inFlight = view.show(raw,mutable);
  mutable.payload = envelope.payload.replace('26.5','39.9');
  const shown = await inFlight;
  check(!shown ? output.hidden : output.textContent.includes('Research preview 26.5 °C'),
    'unsigned replacement appeared after verification started');
  const wrong = await seal(base,other);
  let denied = 0;
  async function reject(adapter,packet,context=raw) {
    check(!await adapter.show(context,packet) && output.hidden && !output.textContent,
      'expected withholding '+denied);
    ++denied;
  }
  await reject(view,wrong.envelope);
  await reject(view,{...envelope,payload:envelope.payload.replace('26.5','27.5')});
  await reject(view,(await seal({...base,expires:now+1})).envelope);
  await reject(view,envelope,{...raw,value:raw.value+1});
  await reject(view,envelope,{...raw,location:'Annai'});
  await reject(view,null);
  const pending = view.show(raw,envelope);
  view.clear();
  check(!await pending && output.hidden,'stale async view');
  await reject(releasePreview(output),envelope);
  for (const patch of [{scope:'other'},{expires:now},{rows:[row,row]},
      {approvals:[]},{approvals:[approval,approval]},
      {approvals:[{...approval,approved:false}]}]) {
    const signed = await seal({...base,...patch});
    await reject(releasePreview(output,signed.trust),signed.envelope);
  }
  const brief = await seal({...base,expires:now+100});
  const transient = releasePreview(output,brief.trust);
  check(await transient.show(raw,brief.envelope) && !output.hidden,'brief preview');
  await new Promise(done=>setTimeout(done,200));
  check(output.hidden && !output.textContent,'expired preview remained visible');
  // Simulate a trusted decision feed withdrawing approval or replacing it.
  const withdrawal = new AbortController();
  const live = releasePreview(output,{...trust,signal:withdrawal.signal});
  check(await live.show(raw,envelope),'active decision');
  withdrawal.abort();
  check(output.hidden && !output.textContent,'withdrawal must remove current preview');
  check(!await live.show(raw,envelope) && output.hidden,'withdrawn packet replay');
  const early = new AbortController();
  const checking = releasePreview(output,{...trust,signal:early.signal});
  const verifying = checking.show(raw,envelope);
  early.abort();
  check(!await verifying && output.hidden,'withdrawal during verification');
  const stale = releasePreview(output,trust);
  const previous = stale.show(raw,envelope);
  const replacement = releasePreview(output,trust);
  check(!await previous && output.hidden,'replacement during verification');
  check(await replacement.show(raw,envelope),'new active decision');
  stale.clear();
  check(!await stale.show(raw,envelope) && !output.hidden,'obsolete adapter reactivation');
  replacement.clear();
  check(output.hidden && !output.textContent,'final cleanup');
  output.remove();
  return denied;
}
