const pool = require('../config/database');
const { HttpError } = require('../middlewares/errorHandler');

const reservaSelect = `SELECT r.id, r.sala_id, r.cliente_id, r.idempotency_key,
  r.data_inicio, r.data_fim, r.qtd_participantes, r.status, r.created_at
  FROM reservas r`;

async function findByIdempotencyKey(key) {
  const [rows] = await pool.execute(`${reservaSelect} WHERE r.idempotency_key = ?`, [key]);
  return rows[0] || null;
}

async function createReserva(input, idempotencyKey) {
  if (!idempotencyKey) throw new HttpError(400, 'O header Idempotency-Key é obrigatório');
  if (idempotencyKey.length > 100) throw new HttpError(400, 'Idempotency-Key deve ter no máximo 100 caracteres');
  const existing = await findByIdempotencyKey(idempotencyKey);
  if (existing) return { reserva: existing, statusCode: 200 };

  const inicio = new Date(input.data_inicio);
  const fim = new Date(input.data_fim);
  const salaId = Number(input.sala_id);
  const clienteId = Number(input.cliente_id);
  const participantes = Number(input.qtd_participantes);
  if (!Number.isInteger(salaId) || salaId < 1 || !Number.isInteger(clienteId) || clienteId < 1 ||
      !Number.isInteger(participantes) || participantes < 1 || !input.data_inicio || !input.data_fim ||
      Number.isNaN(inicio.getTime()) || Number.isNaN(fim.getTime())) {
    throw new HttpError(400, 'Informe sala_id, cliente_id, datas válidas e qtd_participantes positivo');
  }
  if (fim <= inicio) throw new HttpError(400, 'data_fim deve ser posterior a data_inicio');

  const connection = await pool.getConnection();
  let transactionOpen = false;
  try {
    await connection.beginTransaction();
    transactionOpen = true;
    const [salas] = await connection.execute(
      'SELECT id, capacidade_maxima, situacao FROM salas WHERE id = ? FOR UPDATE', [salaId]
    );
    if (!salas.length) throw new HttpError(404, 'Sala não encontrada');
    // Another request with this key may have committed while this request waited for the room lock.
    const [duplicates] = await connection.execute(
      `${reservaSelect} WHERE r.idempotency_key = ?`, [idempotencyKey]
    );
    if (duplicates.length) {
      await connection.commit();
      transactionOpen = false;
      return { reserva: duplicates[0], statusCode: 200 };
    }
    const sala = salas[0];
    if (sala.situacao !== 'DISPONIVEL') throw new HttpError(422, 'Sala indisponível');
    const [clientes] = await connection.execute('SELECT id FROM clientes WHERE id = ?', [clienteId]);
    if (!clientes.length) throw new HttpError(404, 'Cliente não encontrado');
    if (participantes > sala.capacidade_maxima) throw new HttpError(422, 'Quantidade de participantes excede a capacidade da sala');
    const [conflitos] = await connection.execute(
      `SELECT id FROM reservas WHERE sala_id = ? AND status IN ('AGENDADA', 'REALIZADA')
       AND data_inicio < ? AND data_fim > ? LIMIT 1`, [salaId, input.data_fim, input.data_inicio]
    );
    if (conflitos.length) throw new HttpError(409, 'A sala já possui uma reserva nesse período');
    const [result] = await connection.execute(
      `INSERT INTO reservas (sala_id, cliente_id, idempotency_key, data_inicio, data_fim, qtd_participantes)
       VALUES (?, ?, ?, ?, ?, ?)`,
      [salaId, clienteId, idempotencyKey, input.data_inicio, input.data_fim, participantes]
    );
    await connection.commit();
    transactionOpen = false;
    const [rows] = await pool.execute(`${reservaSelect} WHERE r.id = ?`, [result.insertId]);
    return { reserva: rows[0], statusCode: 201 };
  } catch (err) {
    if (transactionOpen) await connection.rollback();
    if (err.code === 'ER_DUP_ENTRY') {
      const saved = await findByIdempotencyKey(idempotencyKey);
      if (saved) return { reserva: saved, statusCode: 200 };
    }
    throw err;
  } finally {
    connection.release();
  }
}

module.exports = { createReserva };
