# WorkHub API

API REST para gerenciamento de unidades, salas, clientes e reservas de salas de coworking. Implementada em Node.js, Express e MySQL 8+ com `mysql2/promise`.

## Contexto acadêmico

Este projeto foi desenvolvido como atividade da disciplina de Banco de Dados I. A API aplica conceitos de modelagem relacional, integridade referencial, transações, controle de concorrência e idempotência em um sistema de reservas de salas.

## Requisitos

- Node.js 18 ou superior
- MySQL 8.0.16 ou superior (para aplicação efetiva das constraints `CHECK`)

## Configuração

1. Crie o schema e carregue os dados iniciais:

   ```sh
   mysql -u root -p < database/schema.sql
   mysql -u root -p < database/seed.sql
   ```

2. Copie `.env.example` para `.env` e ajuste as credenciais do banco.
3. Instale e inicie:

   ```sh
   npm install
   npm start
   ```

A API escuta em `http://localhost:3000` por padrão. `GET /health` verifica se o processo está ativo.

## Endpoints

| Método | Caminho | Descrição |
| --- | --- | --- |
| POST, GET | `/unidades` | Cria/lista unidades |
| POST, GET | `/salas` | Cria/lista salas |
| GET | `/salas/disponiveis?inicio=...&fim=...&capacidade=...` | Lista salas disponíveis no período |
| GET | `/salas/:id/reservas?inicio=...&fim=...` | Lista reservas de uma sala; período opcional |
| POST, GET | `/clientes` | Cria/lista clientes |
| GET | `/clientes/:id/reservas` | Lista reservas do cliente |
| POST | `/reservas` | Cria reserva; exige `Idempotency-Key` |
| PATCH | `/reservas/:id/cancelar` | Cancela reserva agendada |
| GET | `/reservas/:id` | Detalhes da reserva com sala, unidade e cliente |
| GET | `/relatorios/utilizacao-salas?inicio=...&fim=...` | Contagem de reservas realizadas por sala |

Datas devem ser informadas em formato compatível com MySQL `DATETIME`, por exemplo `2030-06-15 14:00:00`. `POST /reservas` retorna `201` para uma nova reserva, `200` para repetição da mesma chave idempotente, `409` para conflito de horário, `422` para sala indisponível ou capacidade excedida, e `404` quando sala/cliente não existe.

O serviço serializa criações por sala usando `SELECT ... FOR UPDATE` dentro de transação. Reservas `AGENDADA` e `REALIZADA` bloqueiam períodos sobrepostos; reservas canceladas não bloqueiam disponibilidade.

## Teste de concorrência

Com MySQL e API em execução e uma sala disponível sem reservas no próximo horário gerado:

```sh
npm run test:concurrency
```

O script envia 10 criações concorrentes para a mesma sala/período e exige uma resposta `201` e nove `409`. Depois verifica o reenvio da mesma `Idempotency-Key` (`200`, mesma reserva). Configure `API_BASE_URL`, `TEST_SALA_ID` e `TEST_CLIENTE_ID` para outro ambiente/dados.
