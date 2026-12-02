class HttpError extends Error {
  constructor(status, message, details) {
    super(message);
    this.status = status;
    this.details = details;
  }
}

function notFoundHandler(req, res, next) {
  next(new HttpError(404, `Rota não encontrada: ${req.method} ${req.originalUrl}`));
}

function errorHandler(err, req, res, next) {
  if (res.headersSent) return next(err);
  let status = err.status || 500;
  let message = err.message || 'Erro interno do servidor';
  if (err.code === 'ER_DUP_ENTRY') {
    status = 409;
    message = 'Registro duplicado';
  } else if (err.code === 'ER_NO_REFERENCED_ROW_2') {
    status = 404;
    message = 'Registro relacionado não encontrado';
  } else if (err.code === 'ER_BAD_NULL_ERROR' || err.code === 'ER_CHECK_CONSTRAINT_VIOLATED') {
    status = 400;
    message = 'Dados inválidos';
  }
  if (status >= 500) console.error(err);
  const body = { error: message };
  if (err.details) body.details = err.details;
  res.status(status).json(body);
}

module.exports = { HttpError, notFoundHandler, errorHandler };
