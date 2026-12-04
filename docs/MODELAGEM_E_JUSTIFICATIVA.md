# Modelagem de Dados e Justificativa Técnica — WorkHub API

Este documento apresenta a modelagem conceitual (Modelo Entidade-Relacionamento), a representação visual compatível com Draw.io, o Modelo Relacional e a justificativa técnica detalhada das decisões de projeto e persistência adotadas na API de reservas de salas de coworking da WorkHub, garantindo total coerência com o esquema físico (`mysql/init/01-schema.sql`) e a implementação em FastAPI.

---

## 1. Diagrama Entidade-Relacionamento (Compatível com Draw.io)

Para visualizar ou editar este diagrama no **Draw.io** (`app.diagrams.net`):
1. Acesse **Arrange** (Organizar) > **Insert** (Inserir) > **Advanced** (Avançado) > **Mermaid**.
2. Cole o bloco de código abaixo e clique em **Insert**.

```mermaid
erDiagram
    UNIDADES ||--o{ SALAS : "possui (1:N)"
    SALAS ||--o{ RESERVAS : "contem (1:N)"
    CLIENTES ||--o{ RESERVAS : "realiza (1:N)"

    UNIDADES {
        int id PK
        string nome
        string cidade
        string estado
        string endereco
        boolean ativa
        datetime criado_em
        datetime atualizado_em
    }

    SALAS {
        int id PK
        int unidade_id FK
        string nome
        int capacidade
        enum situacao
        string descricao
        datetime criado_em
        datetime atualizado_em
    }

    CLIENTES {
        int id PK
        string nome
        string email UK
        string telefone
        string empresa
        datetime criado_em
        datetime atualizado_em
    }

    RESERVAS {
        int id PK
        int sala_id FK
        int cliente_id FK
        string idempotency_key UK
        datetime data_inicio
        datetime data_fim
        int qtd_participantes
        enum status
        string observacoes
        datetime criado_em
        datetime atualizado_em
    }
```

---

## 2. Modelo Entidade-Relacionamento (MER) — Visão Conceitual

O sistema foi modelado a partir das regras operacionais da administração de espaços de coworking da WorkHub, estruturando-se em quatro entidades centrais:

- **Unidade (`UNIDADES`):** Representa cada unidade física de coworking onde as salas de reunião estão localizadas.
  - **Atributos:** `id` (Identificador único), `nome`, `cidade`, `estado`, `endereco`, `ativa` (controle de operação lógica) e metadados de auditoria (`criado_em`, `atualizado_em`).
  - **Relacionamento e Cardinalidade:** Uma unidade possui **0 ou N** salas (`1:N`), e toda sala pertence obrigatoriamente a **1** unidade.
- **Sala (`SALAS`):** Representa um espaço de reunião disponibilizado para agendamento dentro de uma unidade.
  - **Atributos:** `id` (Identificador único), `nome`, `capacidade` (lotação máxima de participantes), `situacao` (`DISPONIVEL` ou `INDISPONIVEL`), `descricao` e auditoria (`criado_em`, `atualizado_em`).
  - **Relacionamentos e Cardinalidades:** Pertence obrigatoriamente a **1** unidade (`N:1`); pode estar vinculada a **0 ou N** reservas ao longo do tempo (`1:N`).
- **Cliente (`CLIENTES`):** Representa o usuário ou organização previamente cadastrado para solicitar reservas.
  - **Atributos:** `id` (Identificador único), `nome`, `email` (identificador natural único no sistema), `telefone`, `empresa` e auditoria (`criado_em`, `atualizado_em`).
  - **Relacionamento e Cardinalidade:** Um cliente cadastrado pode realizar **0 ou N** reservas ao longo do tempo (`1:N`).
- **Reserva (`RESERVAS`):** Entidade associativa/transacional que registra o agendamento de uma sala por um cliente em um intervalo de tempo determinado.
  - **Atributos:** `id` (Identificador único), `data_inicio`, `data_fim`, `qtd_participantes`, `status` (`AGENDADA`, `REALIZADA`, `CANCELADA`), `idempotency_key` (chave única de controle de requisição), `observacoes` e auditoria (`criado_em`, `atualizado_em`).
  - **Relacionamentos e Cardinalidades:** Pertence obrigatoriamente a **1** sala (`N:1`) e a **1** cliente (`N:1`).

---

## 3. Modelo Relacional

O mapeamento do modelo conceitual para o banco de dados relacional **MySQL 8.4 (InnoDB)** define as seguintes tabelas, chaves, tipos de dados e restrições de integridade:

### 3.1. Tabela: `unidades`
Armazena os dados cadastrais das filiais/unidades físicas da WorkHub.
- `id`: `INT` — `PRIMARY KEY`, `AUTO_INCREMENT`, `NOT NULL`
- `nome`: `VARCHAR(120)` — `NOT NULL`
- `cidade`: `VARCHAR(80)` — `NOT NULL`
- `estado`: `CHAR(2)` — `NOT NULL`
- `endereco`: `VARCHAR(255)` — `NOT NULL`
- `ativa`: `TINYINT(1)` — `NOT NULL`, `DEFAULT 1`
- `criado_em`: `TIMESTAMP` — `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP`
- `atualizado_em`: `TIMESTAMP` — `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP`
- **Índices:** `INDEX idx_unidades_cidade_ativa (cidade, ativa)`

### 3.2. Tabela: `salas`
Armazena as salas de reunião vinculadas às unidades físicas.
- `id`: `INT` — `PRIMARY KEY`, `AUTO_INCREMENT`, `NOT NULL`
- `unidade_id`: `INT` — `NOT NULL`, `FOREIGN KEY` referenciando `unidades(id)` (`ON DELETE RESTRICT`, `ON UPDATE CASCADE`)
- `nome`: `VARCHAR(100)` — `NOT NULL`
- `capacidade`: `INT` — `NOT NULL`, `CHECK (capacidade > 0)`
- `situacao`: `ENUM('DISPONIVEL', 'INDISPONIVEL')` — `NOT NULL`, `DEFAULT 'DISPONIVEL'`
- `descricao`: `VARCHAR(255)` — `NULL`
- `criado_em`: `TIMESTAMP` — `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP`
- `atualizado_em`: `TIMESTAMP` — `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP`
- **Restrições Compostas e Índices:**
  - `UNIQUE KEY uq_salas_unidade_nome (unidade_id, nome)` — Impede que existam duas salas com o mesmo nome dentro de uma mesma unidade física.
  - `INDEX idx_salas_unidade_situacao (unidade_id, situacao)`

### 3.3. Tabela: `clientes`
Armazena o cadastro dos clientes aptos a reservar salas.
- `id`: `INT` — `PRIMARY KEY`, `AUTO_INCREMENT`, `NOT NULL`
- `nome`: `VARCHAR(150)` — `NOT NULL`
- `email`: `VARCHAR(180)` — `NOT NULL`, `UNIQUE KEY uq_clientes_email`
- `telefone`: `VARCHAR(30)` — `NULL`
- `empresa`: `VARCHAR(120)` — `NULL`
- `criado_em`: `TIMESTAMP` — `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP`
- `atualizado_em`: `TIMESTAMP` — `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP`

### 3.4. Tabela: `reservas`
Armazena os agendamentos realizados, mantendo o histórico completo de uso e cancelamentos.
- `id`: `INT` — `PRIMARY KEY`, `AUTO_INCREMENT`, `NOT NULL`
- `sala_id`: `INT` — `NOT NULL`, `FOREIGN KEY` referenciando `salas(id)` (`ON DELETE RESTRICT`, `ON UPDATE CASCADE`)
- `cliente_id`: `INT` — `NOT NULL`, `FOREIGN KEY` referenciando `clientes(id)` (`ON DELETE RESTRICT`, `ON UPDATE CASCADE`)
- `idempotency_key`: `VARCHAR(100)` — `NOT NULL`, `UNIQUE KEY uq_reservas_idempotency_key`
- `data_inicio`: `DATETIME` — `NOT NULL`
- `data_fim`: `DATETIME` — `NOT NULL`
- `qtd_participantes`: `INT` — `NOT NULL`, `CHECK (qtd_participantes > 0)`
- `status`: `ENUM('AGENDADA', 'REALIZADA', 'CANCELADA')` — `NOT NULL`, `DEFAULT 'AGENDADA'`
- `observacoes`: `VARCHAR(255)` — `NULL`
- `criado_em`: `TIMESTAMP` — `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP`
- `atualizado_em`: `TIMESTAMP` — `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP`
- **Restrições de Domínio (`CHECK`):**
  - `CHECK (data_fim > data_inicio)` — Garante no nível do SGBD que o horário de término seja estritamente posterior ao horário de início.
  - `CHECK (qtd_participantes > 0)` — Impede reservas sem participantes.
- **Índices de Desempenho:**
  - `INDEX idx_reservas_sala_periodo (sala_id, status, data_inicio, data_fim)` — Otimiza consultas de detecção de conflitos de horário, listagem de disponibilidade e geração de relatórios de utilização.
  - `INDEX idx_reservas_cliente_inicio (cliente_id, data_inicio)` — Acelera a listagem histórica e cronológica de reservas por cliente.

---

## 4. Justificativa Técnica das Decisões de Persistência

### 4.1. Normalização e Coerência Estrutural
O modelo encontra-se na **Terceira Forma Normal (3FN)**. A separação entre `unidades`, `salas`, `clientes` e `reservas` elimina redundâncias e anomalias de inserção, atualização e exclusão presentes no controle anterior por planilhas. Alterar o endereço de uma unidade ou o e-mail de um cliente exige atualização em apenas um único registro, mantendo a integridade histórica de todas as reservas associadas.

### 4.2. Integridade Referencial e Proteção contra Exclusões Indevidas
As chaves estrangeiras (`FOREIGN KEY`) com `NOT NULL` impedem a criação de salas sem unidade ou de reservas vinculadas a clientes ou salas inexistentes. Optou-se pela política `ON DELETE RESTRICT` em todos os relacionamentos para evitar que a exclusão física de uma unidade, sala ou cliente apague silenciosamente o histórico operacional e gerencial das reservas realizadas.

### 4.3. Delegação de Regras de Negócio ao SGBD
Para evitar que falhas na aplicação ou acessos diretos ao banco corrompam os dados, as restrições fundamentais do case foram aplicadas diretamente no MySQL:
- **Domínios Fechados (`ENUM`):** Garantem que uma sala assuma exclusivamente `DISPONIVEL` ou `INDISPONIVEL`, e que uma reserva transite apenas entre `AGENDADA`, `REALIZADA` ou `CANCELADA`.
- **Consistência Temporal e Física (`CHECK`):** As restrições `data_fim > data_inicio`, `capacidade > 0` e `qtd_participantes > 0` impedem registros fisicamente impossíveis ou intervalos de tempo invertidos diretamente no motor do banco.
- **Unicidade (`UNIQUE`):** O índice único composto `(unidade_id, nome)` em `salas` evita ambiguidade operacional dentro de uma mesma unidade (permitindo nomes iguais em unidades distintas), enquanto `clientes.email` único previne cadastros duplicados.

### 4.4. Tratamento de Concorrência, Prevenção de Deadlocks e Atomicidade (InnoDB)
O requisito crítico de impedir reservas conflitantes sob requisições simultâneas foi resolvido combinando o motor transacional **InnoDB** com **Bloqueio Pessimista (`SELECT ... FOR UPDATE`)**:
1. Ao receber uma solicitação de reserva (`POST /reservas`) ou atualização (`PATCH /reservas/{id}`), a API inicia uma transação explícita.
2. A linha correspondente à sala desejada na tabela `salas` é bloqueada com `FOR UPDATE` (e, em caso de troca de sala no `PATCH`, as salas são bloqueadas em ordem crescente de `id` para evitar *deadlocks*).
3. Qualquer outra requisição concorrente para a mesma sala aguarda a liberação do bloqueio antes de verificar a disponibilidade, enquanto requisições para outras salas seguem em paralelo.
4. Dentro da mesma transação, valida-se se a unidade está ativa, a situação da sala (`DISPONIVEL`), o limite de capacidade (`qtd_participantes <= sala.capacidade`) e a ausência de sobreposição com reservas ativas (`status IN ('AGENDADA', 'REALIZADA')`, satisfazendo `data_inicio_existente < data_fim_nova AND data_fim_existente > data_inicio_nova`). Reservas com status `CANCELADA` são ignoradas na checagem, liberando o horário conforme exigido pelo negócio.
5. Caso qualquer validação falhe, executa-se `ROLLBACK`; caso contrário, a reserva é persistida e confirmada com `COMMIT`, eliminando qualquer risco de atualização parcial.

### 4.5. Idempotência de Requisições
Para cumprir a regra de que *"uma mesma requisição não poderá gerar duas reservas para o mesmo atendimento"*, exige-se o cabeçalho `Idempotency-Key`, armazenado na coluna `idempotency_key` com restrição `UNIQUE KEY` na tabela `reservas`. Se um cliente sofrer instabilidade de rede e reenviar a mesma requisição com a mesma chave, o banco impede a duplicação e a API retorna a reserva já registrada (`HTTP 200 OK`) sem criar um novo agendamento.

### 4.6. Otimização de Consultas e Relatórios
Para sustentar o relatório de quantidade de reservas realizadas por sala em determinado período (`status = 'REALIZADA'`) e a consulta de salas disponíveis sem varreduras completas (*Full Table Scan*), o índice composto `idx_reservas_sala_periodo (sala_id, status, data_inicio, data_fim)` cobre diretamente os predicados de filtro de sala, estado e intervalo temporal.