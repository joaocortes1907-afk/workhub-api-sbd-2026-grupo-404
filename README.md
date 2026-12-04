# WorkHub API — Reserva de Espaços em Coworking (Case 01)

API REST desenvolvida com **FastAPI**, **SQLAlchemy (async)** e **MySQL 8.4** para gestão de unidades físicas, salas de reunião, clientes e reservas da **WorkHub**, garantindo consistência transacional sob alta concorrência, integridade referencial no SGBD e idempotência nas operações de agendamento.

---

## Documentação de Arquitetura, Modelagem e Persistência

Toda a fundamentação conceitual, lógica e física exigida pela avaliação encontra-se documentada e alinhada ao esquema do banco de dados:

* **Modelo ER (Mermaid / Draw.io), Modelo Relacional e Justificativa Técnica:** [`docs/MODELAGEM_E_JUSTIFICATIVA.md`](docs/MODELAGEM_E_JUSTIFICATIVA.md)
* **Script DDL Completo (Criação de Tabelas, Chaves, `CHECK` e Índices):** [`mysql/init/01-schema.sql`](mysql/init/01-schema.sql)
* **Script DML de Inicialização / Demonstração (Seed Idempotente):** [`mysql/init/02-seed.sql`](mysql/init/02-seed.sql)
* **Código-fonte da API (FastAPI + SQLAlchemy Async):** [`app/`](app/)
* **Infraestrutura Containerizada:** [`Dockerfile`](Dockerfile) e [`docker-compose.yml`](docker-compose.yml)
* **Collection de Testes (Insomnia):** [`insomnia/WorkHub_Insomnia_Collection.json`](insomnia/WorkHub_Insomnia_Collection.json)
* **Teste Automatizado de Concorrência e Idempotência:** [`tests/concurrency.py`](tests/concurrency.py)

---

## Como Executar

### Pré-requisitos
* **Docker** e **Docker Compose** instalados.

### Subindo a Aplicação (API + MySQL)
Na raiz do repositório, execute apenas:

```bash
docker compose up
```

Esse comando realiza automaticamente:
1. A inicialização do contêiner **MySQL 8.4** na porta `3307` do host (`3306` interna), executando `01-schema.sql` e `02-seed.sql` na primeira inicialização para criar a estrutura e popular os dados de demonstração.
2. A espera pelo *healthcheck* do banco de dados.
3. A inicialização da **API FastAPI** na porta `8000`.

### Endpoints Principais de Verificação
* **Documentação Interativa (Swagger UI):** `http://localhost:8000/docs`
* **Healthcheck (API + Banco):** `http://localhost:8000/health`

---

## Rotas Implementadas

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `GET` | `/health` | Verifica disponibilidade da API e conexão com o MySQL |
| `POST` | `/unidades` | Cadastra uma nova unidade física |
| `GET` | `/unidades` | Lista unidades (filtros opcionais: `cidade`, `ativa`) |
| `GET` | `/unidades/{id}` | Consulta detalhes de uma unidade |
| `PATCH` | `/unidades/{id}` | Atualiza dados ou ativa/desativa uma unidade |
| `POST` | `/salas` | Cadastra uma sala vinculada a uma unidade |
| `GET` | `/salas` | Lista salas (filtros: `unidade_id`, `situacao`, `capacidade_min`) |
| `GET` | `/salas/disponiveis` | Lista salas disponíveis para um intervalo (`data_inicio`, `data_fim`, `capacidade_min`, `unidade_id`) |
| `GET` | `/salas/{id}` | Consulta detalhes de uma sala |
| `PATCH` | `/salas/{id}` | Atualiza capacidade, situação (`DISPONIVEL`/`INDISPONIVEL`) ou dados da sala |
| `GET` | `/salas/{id}/reservas` | Lista reservas de uma sala em um período |
| `POST` | `/clientes` | Cadastra um novo cliente |
| `GET` | `/clientes` | Lista clientes cadastrados |
| `GET` | `/clientes/{id}` | Consulta detalhes de um cliente |
| `PATCH` | `/clientes/{id}` | Atualiza dados cadastrais do cliente |
| `GET` | `/clientes/{id}/reservas` | Lista reservas de um cliente específico |
| `POST` | `/reservas` | Cria uma reserva (exige cabeçalho `Idempotency-Key`) |
| `GET` | `/reservas` | Lista reservas com filtros (`sala_id`, `cliente_id`, `status`, `data_inicio`, `data_fim`) |
| `GET` | `/reservas/{id}` | Consulta uma reserva específica |
| `PATCH` | `/reservas/{id}` | Atualiza horário, sala, participantes ou status (`REALIZADA`/`CANCELADA`) |
| `POST` | `/reservas/{id}/cancelar` | Cancela uma reserva ativa, liberando o horário |
| `GET` | `/relatorios/utilizacao-salas` | Apresenta, por sala, a quantidade de reservas `REALIZADA` no período |

---

## Testes e Validação

### 1. Collection do Insomnia
1. Abra o **Insomnia**.
2. Importe o arquivo `insomnia/WorkHub_Insomnia_Collection.json`.
3. Execute as pastas na ordem sugerida (`00 - Health`, `01 - Unidades`, `02 - Salas`, `03 - Clientes`, `04 - Reservas`, `05 - Relatórios`) para validar cadastros, idempotência, conflitos de horário (`409`), cancelamentos e relatórios.

### 2. Teste Automatizado de Concorrência e Idempotência
Com a aplicação em execução (`docker compose up`), execute em outro terminal (utiliza apenas biblioteca padrão do Python 3):

```bash
python tests/concurrency.py
```

O script dispara **10 requisições simultâneas** para a mesma sala e mesmo horário e valida que:
* Apenas **1 reserva** é confirmada (`HTTP 201 Created`);
* As **9 requisições concorrentes** são bloqueadas por conflito (`HTTP 409 Conflict`);
* O reenvio da requisição vencedora com a mesma `Idempotency-Key` retorna a mesma reserva sem duplicidade (`HTTP 200 OK`).