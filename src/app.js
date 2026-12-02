require('dotenv').config();
const express = require('express');
const routes = require('./routes');
const { notFoundHandler, errorHandler } = require('./middlewares/errorHandler');

const app = express();
app.disable('x-powered-by');
app.use(express.json({ limit: '1mb' }));
app.get('/health', (req, res) => res.json({ status: 'ok', service: 'workhub-api' }));
app.use(routes);
app.use(notFoundHandler);
app.use(errorHandler);

module.exports = app;
