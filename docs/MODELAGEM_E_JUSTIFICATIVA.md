# Modelagem de Dados e Justificativa Técnica - WorkHub API

Este documento apresenta a modelagem conceitual (Modelo Entidade-Relacionamento), a representação visual compatível com Draw.io, o Modelo Relacional e a justificativa técnica detalhada das decisões de projeto e persistência adotadas na API de reservas de salas de coworking da WorkHub.

---

## 1. Diagrama Entidade-Relacionamento (Compatível com Draw.io)

Para visualizar ou editar este diagrama no **Draw.io** (`app.diagrams.net`):
1. Acesse **Arrange** (Organizar) > **Insert** (Inserir) > **Advanced** (Avançado) > **Mermaid**.
2. Cole o bloco de código abaixo e clique em **Insert**.

```mermaid
erDiagram
    UNIDADES ||--o{ SALAS : "possui"
    SALAS ||--o{ RESERVAS : "contem"
    CLIENTES ||--o{ RESERVAS : "realiza"

    UNIDADES {
        int id PK
        string nome UK
        string endereco
    }

    SALAS {
        int id PK
        int unidade_id FK
        string nome
        int capacidade
        enum situacao
    }

    CLIENTES {
        int id PK
        string nome
        string email UK
        string telefone
    }

    RESERVAS {
        int id PK
        int cliente_id FK
        int sala_id FK
        datetime inicio
        datetime fim
        enum status
        string idempotency_key UK
    }
```

---

## 2. Modelo Entidade-Relacionamento (MER) — Visão Conceitual

O sistema foi modelado a partir das regras operacionais da administração de espaços de coworking da WorkHub, estruturando-se em quatro entidades centrais:

* **Unidade:** Representa a unidade física onde as salas de reunião estão localizadas.
  * **Atributos:** `id` (Identificador único), `nome` (Identificação única da unidade) e `endereco`.
  * **Relacionamento e Cardinalidade:** Uma unidade possui **1 para N** salas (`1:N`).
* **Sala:** Representa um espaço de reunião disponibilizado para locação.
  * **Atributos:** `id` (Identificador único), `nome`, `capacidade` (lotação máxima de participantes) e `situacao` (`DISPONIVEL` ou `INDISPONIVEL`).
  * **Relacionamentos e Cardinalidades:** Pertence obrigatoriamente a **1** unidade (`N:1`); pode estar vinculada a **0 ou N** reservas ao longo do tempo (`1:N`).
* **Cliente:** Representa o usuário ou empresa previamente cadastrado para solicitar reservas.
  * **Atributos:** `id` (Identificador único), `nome`, `email` (único no sistema) e `telefone`.
  * **Relacionamento e Cardinalidade:** Um cliente pode realizar **0 ou N** reservas ao longo do tempo (`1:N`).
* **Reserva:** Entidade associativa/transacional que registra o agendamento de uma sala por um cliente em um intervalo de tempo determinado.
  * **Atributos:** `id` (Identificador único), `inicio` (data/hora inicial), `fim` (data/hora final), `status` (`AGENDADA`, `REALIZADA`, `CANCELADA`) e `idempotency_key` (chave única de controle de requisição).
  * **Relacionamentos e Cardinalidades:** Pertence obrigatoriamente a **1** cliente (`N:1`) e a **1** sala (`N:1`).

---

## 3. Modelo Relacional

O mapeamento do modelo conceitual para o banco de dados relacional **MySQL 8.4 (InnoDB)** define as seguintes tabelas, chaves, tipos de dados e restrições de integridade:

### 3.1. Tabela: `unidades`
Armazena os dados cadastrais das filiais/unidades da WorkHub.
* `id`: `INT` — `PRIMARY KEY`, `AUTO_INCREMENT`, `NOT NULL`
* `nome`: `VARCHAR(120)` — `NOT NULL`, `UNIQUE`
* `endereco`: `VARCHAR(255)` — `NOT NULL`

### 3.2. Tabela: `salas`
Armazena as salas de reunião vinculadas às unidades.
* `id`: `INT` — `PRIMARY KEY`, `AUTO_INCREMENT`, `NOT NULL`
* `unidade_id`: `INT` — `NOT NULL`, `FOREIGN KEY` referenciando `unidades(id)` (`ON DELETE RESTRICT`)
* `nome`: `VARCHAR(100)` — `NOT NULL`
* `capacidade`: `INT` — `NOT NULL`, `CHECK (capacidade > 0)`
* `situacao`: `ENUM('DISPONIVEL', 'INDISPONIVEL')` — `NOT NULL`, `DEFAULT 'DISPONIVEL'`
* **Restrições Compostas:** `UNIQUE (unidade_id, nome)` — Impede que existam duas salas com o mesmo nome dentro de uma mesma unidade física.

### 3.3. Tabela: `clientes`
Armazena o cadastro dos clientes aptos a reservar salas.
* `id`: `INT` — `PRIMARY KEY`, `AUTO_INCREMENT`, `NOT NULL`
* `nome`: `VARCHAR(150)` — `NOT NULL`
* `email`: `VARCHAR(180)` — `NOT NULL`, `UNIQUE`
* `telefone`: `VARCHAR(30)` — `NULL`

### 3.4. Tabela: `reservas`
Armazena os agendamentos realizados, mantendo o histórico completo de uso e cancelamentos.
* `id`: `INT` — `PRIMARY KEY`, `AUTO_INCREMENT`, `NOT NULL`
* `cliente_id`: `INT` — `NOT NULL`, `FOREIGN KEY` referenciando `clientes(id)` (`ON DELETE RESTRICT`)
* `sala_id`: `INT` — `NOT NULL`, `FOREIGN KEY` referenciando `salas(id)` (`ON DELETE RESTRICT`)
* `inicio`: `DATETIME` — `NOT NULL`
* `fim`: `DATETIME` — `NOT NULL`
* `status`: `ENUM('AGENDADA', 'REALIZADA', 'CANCELADA')` — `NOT NULL`, `DEFAULT 'AGENDADA'`
* `idempotency_key`: `VARCHAR(100)` — `NOT NULL`, `UNIQUE`
* **Restrições de Domínio (`CHECK`):**
  * `CHECK (inicio < fim)` — Garante no nível do SGBD que o horário de término seja estritamente posterior ao horário de início.
* **Índices de Desempenho:**
  * `INDEX idx_reservas_sala_periodo (sala_id, status, inicio, fim)` — Otimiza consultas de detecção de conflitos de horário, listagem de disponibilidade e geração de relatórios de utilização.
  * `INDEX idx_reservas_cliente (cliente_id)` — Acelera a listagem histórica de reservas por cliente.

---

## 4. Justificativa Técnica das Decisões de Persistência

### 4.1. Normalização e Coerência Estrutural
O modelo encontra-se na **Terceira Forma Normal (3FN)**. A separação entre `unidades`, `salas`, `clientes` e `reservas` elimina anomalias de inserção, atualização e exclusão. Por exemplo, alterar o endereço de uma unidade ou o e-mail de um cliente exige atualização em apenas um único registro, mantendo a integridade histórica de todas as reservas associadas.

### 4.2. Integridade Referencial e Proteção contra Exclusões Indevidas
As chaves estrangeiras (`FOREIGN KEY`) impedem a criação de salas sem unidade ou de reservas vinculadas a clientes ou salas inexistentes. Optou-se pela política `RESTRICT` nas exclusões para evitar que a remoção de uma unidade, sala ou cliente apague silenciosamente o histórico operacional e financeiro das reservas realizadas.

### 4.3. Delegação de Regras de Negócio ao SGBD
Para evitar que falhas na aplicação ou acessos diretos ao banco corrompam os dados, as restrições fundamentais do case foram aplicadas diretamente no MySQL:
* **Domínios Fechados (`ENUM`):** Garantem que uma sala assuma exclusivamente `DISPONIVEL` ou `INDISPONIVEL`, e que uma reserva transite apenas entre `AGENDADA`, `REALIZADA` ou `CANCELADA`.
* **Consistência Temporal e Física (`CHECK`):** As restrições `inicio < fim` e `capacidade > 0` impedem registros fisicamente impossíveis ou intervalos de tempo invertidos.
* **Unicidade (`UNIQUE`):** O índice único composto `(unidade_id, nome)` em `salas` evita ambiguidade operacional dentro de uma mesma unidade, enquanto o e-mail único em `clientes` previne cadastros duplicados.

### 4.4. Tratamento de Concorrência e Atomicidade (Transações InnoDB)
O requisito crítico de impedir reservas conflitantes sob requisições simultâneas foi resolvido combinando o motor transacional **InnoDB** com **Bloqueio Pessimista (`SELECT ... FOR UPDATE`)**:
1. Ao receber uma solicitação de reserva, a API inicia uma transação explícita.
2. A linha correspondente à sala desejada na tabela `salas` é bloqueada com `FOR UPDATE`.
3. Qualquer outra requisição concorrente para a mesma sala aguarda a liberação do bloqueio antes de verificar a disponibilidade.
4. Dentro da mesma transação, valida-se a situação da sala (`DISPONIVEL`), a capacidade máxima e a ausência de sobreposição com reservas ativas (`status IN ('AGENDADA', 'REALIZADA')`). Reservas com status `CANCELADA` são ignoradas na checagem de conflito, liberando o horário conforme exigido pelo negócio.
5. Caso qualquer validação falhe, executa-se `ROLLBACK`; caso contrário, a reserva é persistida e confirmada com `COMMIT`.

### 4.5. Idempotência de Requisições
Para cumprir a regra de que *"uma mesma requisição não poderá gerar duas reservas para o mesmo atendimento"*, foi incluída a coluna `idempotency_key` com restrição `UNIQUE` na tabela `reservas`. Se um cliente sofrer instabilidade de rede e reenviar a mesma requisição com a mesma chave, o banco impede a duplicação e a API retorna a reserva já registrada sem criar um novo agendamento.

### 4.6. Otimização de Consultas e Relatórios
Para sustentar o relatório de quantidade de reservas realizadas por sala em determinado período e a consulta de salas disponíveis, o índice composto `(sala_id, status, inicio, fim)` permite que o otimizador do MySQL filtre intervalos de datas e estados sem realizar varreduras completas (*Full Table Scan*) na tabela de reservas.
