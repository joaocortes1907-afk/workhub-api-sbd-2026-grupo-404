require('dotenv').config();
const app = require('./src/app');
const pool = require('./src/config/database');

const port = Number(process.env.PORT || 3000);
const server = app.listen(port, () => console.log(`WorkHub API escutando na porta ${port}`));

async function shutdown(signal) {
  console.log(`Recebido ${signal}; encerrando WorkHub API...`);
  server.close(async () => {
    await pool.end();
    process.exit(0);
  });
  setTimeout(() => process.exit(1), 10000).unref();
}

process.on('SIGINT', () => shutdown('SIGINT'));
process.on('SIGTERM', () => shutdown('SIGTERM'));
