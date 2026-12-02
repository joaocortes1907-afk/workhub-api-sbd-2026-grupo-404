const pool = require('../config/database');
const { HttpError } = require('../middlewares/errorHandler');

async function create(req, res, next) {
  try {
    const { nome, endereco, cidade, ativo = true } = req.body;
    if (!nome || !endereco || !cidade) throw new HttpError(400, 'nome, endereco e cidade são obrigatórios');
    const [result] = await pool.execute('INSERT INTO unidades (nome, endereco, cidade, ativo) VALUES (?, ?, ?, ?)', [nome, endereco, cidade, Boolean(ativo)]);
    const [rows] = await pool.execute('SELECT * FROM unidades WHERE id = ?', [result.insertId]);
    res.status(201).json(rows[0]);
  } catch (e) { next(e); }
}

async function list(req, res, next) {
  try { const [rows] = await pool.execute('SELECT * FROM unidades ORDER BY id'); res.json(rows); } catch (e) { next(e); }
}

module.exports = { create, list };
