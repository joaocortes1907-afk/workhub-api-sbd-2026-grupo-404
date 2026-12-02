USE workhub;

INSERT INTO unidades (id, nome, endereco, cidade, ativo) VALUES
  (1, 'WorkHub Centro', 'Av. Paulista, 1000', 'São Paulo', TRUE),
  (2, 'WorkHub Pinheiros', 'Rua dos Pinheiros, 250', 'São Paulo', TRUE)
ON DUPLICATE KEY UPDATE nome = VALUES(nome), endereco = VALUES(endereco), cidade = VALUES(cidade), ativo = VALUES(ativo);

INSERT INTO salas (id, unidade_id, nome, capacidade_maxima, situacao) VALUES
  (1, 1, 'Sala Ipê', 8, 'DISPONIVEL'),
  (2, 1, 'Sala Manacá', 12, 'DISPONIVEL'),
  (3, 2, 'Sala Horizonte', 6, 'DISPONIVEL'),
  (4, 2, 'Sala Estúdio', 20, 'INDISPONIVEL')
ON DUPLICATE KEY UPDATE unidade_id = VALUES(unidade_id), nome = VALUES(nome), capacidade_maxima = VALUES(capacidade_maxima), situacao = VALUES(situacao);

INSERT INTO clientes (id, nome, email, documento, telefone) VALUES
  (1, 'Ana Souza', 'ana@example.com', '11111111111', '+55 11 90000-0001'),
  (2, 'Bruno Lima', 'bruno@example.com', '22222222222', '+55 11 90000-0002'),
  (3, 'Carla Mendes', 'carla@example.com', '33333333333', '+55 11 90000-0003')
ON DUPLICATE KEY UPDATE nome = VALUES(nome), email = VALUES(email), documento = VALUES(documento), telefone = VALUES(telefone);

INSERT INTO reservas (id, sala_id, cliente_id, idempotency_key, data_inicio, data_fim, qtd_participantes, status) VALUES
  (1, 1, 1, 'seed-reserva-realizada', '2025-01-10 09:00:00', '2025-01-10 10:00:00', 4, 'REALIZADA'),
  (2, 2, 2, 'seed-reserva-agendada', '2030-06-15 14:00:00', '2030-06-15 15:30:00', 8, 'AGENDADA'),
  (3, 3, 3, 'seed-reserva-cancelada', '2025-02-20 11:00:00', '2025-02-20 12:00:00', 3, 'CANCELADA')
ON DUPLICATE KEY UPDATE sala_id = VALUES(sala_id), cliente_id = VALUES(cliente_id), data_inicio = VALUES(data_inicio), data_fim = VALUES(data_fim), qtd_participantes = VALUES(qtd_participantes), status = VALUES(status);
