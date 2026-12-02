const express = require('express');
const unidade = require('../controllers/unidadeController');
const sala = require('../controllers/salaController');
const cliente = require('../controllers/clienteController');
const reserva = require('../controllers/reservaController');
const pool = require('../config/database');
const { HttpError } = require('../middlewares/errorHandler');

const router = express.Router();

router.post('/unidades', unidade.create);
router.get('/unidades', unidade.list);
router.post('/salas', sala.create);
router.get('/salas', sala.list);
router.get('/salas/disponiveis', sala.available);
router.get('/salas/:id/reservas', sala.reservations);
router.post('/clientes', cliente.create);
router.get('/clientes', cliente.list);
router.get('/clientes/:id/reservas', cliente.reservations);
router.post('/reservas', reserva.create);
router.patch('/reservas/:id/cancelar', reserva.cancel);
router.get('/reservas/:id', reserva.getById);

router.get('/relatorios/utilizacao-salas', async (req, res, next) => {
  try {
    const { inicio, fim } = req.query;
    if (!inicio || !fim || Number.isNaN(Date.parse(inicio)) || Number.isNaN(Date.parse(fim)) || new Date(fim) <= new Date(inicio)) {
      throw new HttpError(400, 'Informe inicio e fim válidos, com fim posterior a inicio');
    }
    const [rows] = await pool.execute(
      `SELECT s.id, s.nome, u.nome AS unidade, COUNT(r.id) AS total_reservas_realizadas
       FROM salas s INNER JOIN unidades u ON u.id = s.unidade_id
       LEFT JOIN reservas r ON r.sala_id = s.id AND r.status = 'REALIZADA'
         AND r.data_inicio >= ? AND r.data_fim <= ?
       GROUP BY s.id, s.nome, u.nome ORDER BY total_reservas_realizadas DESC`, [inicio, fim]
    );
    res.json(rows);
  } catch (e) { next(e); }
});

module.exports = router;
