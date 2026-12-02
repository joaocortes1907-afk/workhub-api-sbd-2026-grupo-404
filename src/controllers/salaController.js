const pool = require('../config/database');
const { HttpError } = require('../middlewares/errorHandler');

function validPeriod(inicio, fim) {
  if (!inicio || !fim || Number.isNaN(Date.parse(inicio)) || Number.isNaN(Date.parse(fim)) || new Date(fim) <= new Date(inicio)) {
    throw new HttpError(400, 'Informe inicio e fim válidos, com fim posterior a inicio');
  }
}

async function create(req, res, next) {
  try {
    const { unidade_id, nome, capacidade_maxima, situacao = 'DISPONIVEL' } = req.body;
    const unidadeId = Number(unidade_id), capacidade = Number(capacidade_maxima);
    if (!Number.isInteger(unidadeId) || unidadeId < 1 || !nome || !Number.isInteger(capacidade) || capacidade < 1 || !['DISPONIVEL', 'INDISPONIVEL'].includes(situacao)) {
      throw new HttpError(400, 'Informe unidade_id, nome, capacidade_maxima positiva e situacao válida');
    }
    const [unit] = await pool.execute('SELECT id FROM unidades WHERE id = ?', [unidadeId]);
    if (!unit.length) throw new HttpError(404, 'Unidade não encontrada');
    const [result] = await pool.execute('INSERT INTO salas (unidade_id, nome, capacidade_maxima, situacao) VALUES (?, ?, ?, ?)', [unidadeId, nome, capacidade, situacao]);
    const [rows] = await pool.execute('SELECT * FROM salas WHERE id = ?', [result.insertId]);
    res.status(201).json(rows[0]);
  } catch (e) { next(e); }
}

async function list(req, res, next) {
  try { const [rows] = await pool.execute('SELECT s.*, u.nome AS unidade FROM salas s INNER JOIN unidades u ON u.id = s.unidade_id ORDER BY s.id'); res.json(rows); } catch (e) { next(e); }
}

async function reservations(req, res, next) {
  try {
    const { inicio, fim } = req.query;
    if (inicio || fim) validPeriod(inicio, fim);
    const [rows] = await pool.execute(
      `SELECT r.* FROM reservas r WHERE r.sala_id = ? AND (? IS NULL OR r.data_inicio >= ?)
       AND (? IS NULL OR r.data_fim <= ?) ORDER BY r.data_inicio`,
      [req.params.id, inicio || null, inicio || null, fim || null, fim || null]
    );
    res.json(rows);
  } catch (e) { next(e); }
}

async function available(req, res, next) {
  try {
    const { inicio, fim, capacidade } = req.query;
    validPeriod(inicio, fim);
    const cap = capacidade === undefined ? null : Number(capacidade);
    if (cap !== null && (!Number.isInteger(cap) || cap < 1)) throw new HttpError(400, 'capacidade deve ser um inteiro positivo');
    const [rows] = await pool.execute(
      `SELECT s.*, u.nome AS unidade FROM salas s INNER JOIN unidades u ON u.id = s.unidade_id
       WHERE s.situacao = 'DISPONIVEL' AND (? IS NULL OR s.capacidade_maxima >= ?)
       AND NOT EXISTS (SELECT 1 FROM reservas r WHERE r.sala_id = s.id
         AND r.status IN ('AGENDADA', 'REALIZADA') AND r.data_inicio < ? AND r.data_fim > ?)
       ORDER BY s.id`, [cap, cap, fim, inicio]
    );
    res.json(rows);
  } catch (e) { next(e); }
}

module.exports = { create, list, reservations, available };
