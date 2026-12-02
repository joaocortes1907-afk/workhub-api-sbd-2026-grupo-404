const pool = require('../config/database');
const { HttpError } = require('../middlewares/errorHandler');

async function create(req, res, next) {
  try {
    const { nome, email, documento, telefone = null } = req.body;
    if (!nome || !email || !documento || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) throw new HttpError(400, 'Informe nome, email válido e documento');
    const [result] = await pool.execute('INSERT INTO clientes (nome, email, documento, telefone) VALUES (?, ?, ?, ?)', [nome, email, documento, telefone]);
    const [rows] = await pool.execute('SELECT * FROM clientes WHERE id = ?', [result.insertId]);
    res.status(201).json(rows[0]);
  } catch (e) { next(e); }
}

async function list(req, res, next) {
  try { const [rows] = await pool.execute('SELECT * FROM clientes ORDER BY id'); res.json(rows); } catch (e) { next(e); }
}

async function reservations(req, res, next) {
  try {
    const [rows] = await pool.execute('SELECT * FROM reservas WHERE cliente_id = ? ORDER BY data_inicio DESC', [req.params.id]);
    res.json(rows);
  } catch (e) { next(e); }
}

module.exports = { create, list, reservations };
