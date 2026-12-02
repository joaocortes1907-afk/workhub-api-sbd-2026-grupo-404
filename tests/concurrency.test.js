const baseUrl = (process.env.API_BASE_URL || 'http://localhost:3000').replace(/\/$/, '');
const salaId = Number(process.env.TEST_SALA_ID || 1);
const clienteId = Number(process.env.TEST_CLIENTE_ID || 1);
const start = new Date(Date.now() + 24 * 60 * 60 * 1000);
start.setUTCMinutes(0, 0, 0);
const end = new Date(start.getTime() + 60 * 60 * 1000);
const dateTime = (date) => date.toISOString().slice(0, 19).replace('T', ' ');
const payload = { sala_id: salaId, cliente_id: clienteId, data_inicio: dateTime(start), data_fim: dateTime(end), qtd_participantes: 1 };

async function main() {
  const requests = Array.from({ length: 10 }, (_, i) => fetch(`${baseUrl}/reservas`, {
    method: 'POST',
    headers: { 'content-type': 'application/json', 'Idempotency-Key': `concurrency-${Date.now()}-${i}` },
    body: JSON.stringify(payload)
  }).then(async (response) => ({ status: response.status, body: await response.json() })));
  const results = await Promise.all(requests);
  const created = results.filter((r) => r.status === 201).length;
  const conflicts = results.filter((r) => r.status === 409).length;
  if (created !== 1 || conflicts !== 9) {
    throw new Error(`Esperado 1 HTTP 201 e 9 HTTP 409; recebido ${created} e ${conflicts}. Respostas: ${JSON.stringify(results)}`);
  }

  const reservation = results.find((r) => r.status === 201).body;
  const key = `idempotency-retry-${Date.now()}`;
  const retryPayload = { ...payload, data_inicio: dateTime(new Date(end.getTime() + 60 * 60 * 1000)), data_fim: dateTime(new Date(end.getTime() + 2 * 60 * 60 * 1000)) };
  const first = await fetch(`${baseUrl}/reservas`, { method: 'POST', headers: { 'content-type': 'application/json', 'Idempotency-Key': key }, body: JSON.stringify(retryPayload) });
  if (first.status !== 201) throw new Error(`Criação inicial do teste idempotente retornou HTTP ${first.status}`);
  const firstBody = await first.json();
  const second = await fetch(`${baseUrl}/reservas`, { method: 'POST', headers: { 'content-type': 'application/json', 'Idempotency-Key': key }, body: JSON.stringify(retryPayload) });
  const secondBody = await second.json();
  if (second.status !== 200 || secondBody.id !== firstBody.id) {
    throw new Error(`Reenvio idempotente esperado HTTP 200 com a mesma reserva; recebido HTTP ${second.status}: ${JSON.stringify(secondBody)}`);
  }
  console.log(`OK: ${created} reserva criada e ${conflicts} conflitos; reenvio idempotente retornou HTTP 200 para reserva ${firstBody.id}. Reserva concorrente: ${reservation.id}`);
}

main().catch((err) => { console.error(err); process.exitCode = 1; });
