const pool = require('../config/database');
const reservaService = require('../services/reservaService');
const { HttpError } = require('../middlewares/errorHandler');

async function create(req, res, next) {
  try {
    const result = await reservaService.createReserva(req.body, req.get('Idempotency-Key'));
    res.status(result.statusCode).json(result.reserva);
  } catch (e) { next(e); }
}

async function cancel(req, res, next) {
  try {
    const [result] = await pool.execute("UPDATE reservas SET status = 'CANCELADA' WHERE id = ? AND status = 'AGENDADA'", [req.params.id]);
    if (!result.affectedRows) {
      const [rows] = await pool.execute('SELECT id, status FROM reservas WHERE id = ?', [req.params.id]);
      if (!rows.length) throw new HttpError(404, 'Reserva não encontrada');
      if (rows[0].status === 'CANCELADA') return res.json(rows[0]);
      throw new HttpError(422, 'Somente reservas agendadas podem ser canceladas');
    }
    const [rows] = await pool.execute('SELECT * FROM reservas WHERE id = ?', [req.params.id]);
    res.json(rows[0]);
  } catch (e) { next(e); }
}

async function getById(req, res, next) {
  try {
    const [rows] = await pool.execute(
      `SELECT r.*, s.nome AS sala, s.capacidade_maxima, u.id AS unidade_id, u.nome AS unidade,
       u.endereco AS unidade_endereco, u.cidade AS unidade_cidade,
       c.nome AS cliente, c.email AS cliente_email, c.documento AS cliente_documento, c.telefone AS cliente_telefone
       FROM reservas r INNER JOIN salas s ON s.id = r.sala_id
       INNER JOIN unidades u ON u.id = s.unidade_id INNER JOIN clientes c ON c.id = r.cliente_id
       WHERE r.id = ?`, [req.params.id]
    );
    if (!rows.length) throw new HttpError(404, 'Reserva não encontrada');
    res.json(rows[0]);
  } catch (e) { next(e); }
}

module.exports = { create, cancel, getById };
