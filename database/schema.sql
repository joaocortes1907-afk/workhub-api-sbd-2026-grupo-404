CREATE DATABASE IF NOT EXISTS workhub
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;
USE workhub;

CREATE TABLE IF NOT EXISTS unidades (
  id INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nome VARCHAR(120) NOT NULL,
  endereco VARCHAR(255) NOT NULL,
  cidade VARCHAR(120) NOT NULL,
  ativo BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS salas (
  id INT UNSIGNED NOT NULL AUTO_INCREMENT,
  unidade_id INT UNSIGNED NOT NULL,
  nome VARCHAR(120) NOT NULL,
  capacidade_maxima INT NOT NULL,
  situacao ENUM('DISPONIVEL', 'INDISPONIVEL') NOT NULL DEFAULT 'DISPONIVEL',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  CONSTRAINT chk_salas_capacidade CHECK (capacidade_maxima > 0),
  CONSTRAINT fk_salas_unidades FOREIGN KEY (unidade_id) REFERENCES unidades(id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS clientes (
  id INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nome VARCHAR(150) NOT NULL,
  email VARCHAR(150) NOT NULL,
  documento VARCHAR(20) NOT NULL,
  telefone VARCHAR(30) NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_clientes_email (email),
  UNIQUE KEY uq_clientes_documento (documento)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS reservas (
  id INT UNSIGNED NOT NULL AUTO_INCREMENT,
  sala_id INT UNSIGNED NOT NULL,
  cliente_id INT UNSIGNED NOT NULL,
  idempotency_key VARCHAR(100) NOT NULL,
  data_inicio DATETIME NOT NULL,
  data_fim DATETIME NOT NULL,
  qtd_participantes INT NOT NULL,
  status ENUM('AGENDADA', 'REALIZADA', 'CANCELADA') NOT NULL DEFAULT 'AGENDADA',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_reservas_idempotency_key (idempotency_key),
  KEY idx_reservas_conflito (sala_id, status, data_inicio, data_fim),
  CONSTRAINT chk_reservas_participantes CHECK (qtd_participantes > 0),
  CONSTRAINT chk_reservas_periodo CHECK (data_fim > data_inicio),
  CONSTRAINT fk_reservas_salas FOREIGN KEY (sala_id) REFERENCES salas(id) ON DELETE RESTRICT,
  CONSTRAINT fk_reservas_clientes FOREIGN KEY (cliente_id) REFERENCES clientes(id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
