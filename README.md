Aqui está o conteúdo completo do novo `README.md` pronto para você substituir no seu repositório. Todas as informações, instruções e tabelas originais foram mantidas intactas, com a adição apenas da seção apontando para o documento `docs/MODELAGEM_E_JUSTIFICATIVA.md`:

```markdown
# WorkHub API

API de reservas de salas de coworking, desenvolvida como atividade acadêmica de Banco de Dados I com **FastAPI** e **MySQL 8.4**.

## Modelagem e Documentação Técnica

A modelagem conceitual (Modelo Entidade-Relacionamento / diagrama compatível com Draw.io), o Modelo Relacional e a justificativa técnica detalhada das decisões de persistência, transações e concorrência estão documentados em:

- 📄 **[Modelagem de Dados e Justificativa Técnica](docs/MODELAGEM_E_JUSTIFICATIVA.md)**

## Executar

Requisitos: Docker Desktop com Docker Compose instalado e em execução. Na raiz do repositório, rode:

```sh
docker compose up

```

O Compose constrói a imagem da API, inicia o MySQL, espera o banco ficar saudável e executa os scripts SQL de criação e seed na primeira inicialização. Não é necessário instalar Python, criar `.env` ou preparar o banco manualmente.

* API: [http://localhost:8000](http://localhost:8000)
* Swagger interativo: [http://localhost:8000/docs](http://localhost:8000/docs)
* OpenAPI JSON: [http://localhost:8000/openapi.json](http://localhost:8000/openapi.json)
* Health check (inclui conexão ao banco): [http://localhost:8000/health](http://localhost:8000/health)
* MySQL no host para clientes como Workbench: `localhost:3307` (dentro do Compose, a API usa `db:3306`)

Para parar os serviços, pressione `Ctrl+C`. Para iniciar em segundo plano, use `docker compose up -d`; para parar, `docker compose down`. Os dados ficam no volume `workhub_mysql_data`. Para apagar o banco e recriar os dados de exemplo do zero, use `docker compose down -v`.

As credenciais do Compose são valores locais de demonstração e podem ser alteradas no `docker-compose.yml` antes de subir os serviços. Não use esses valores em produção.

## Rotas

As respostas de erro usam `detail`; recursos com referências ainda existentes não podem ser excluídos e retornam `409`.

| Método | Caminho | Ação |
| --- | --- | --- |
| GET | `/health` | Confere API e banco |
| POST, GET | `/unidades` | Cadastra e lista unidades |
| GET, PATCH, DELETE | `/unidades/{id}` | Consulta, atualiza ou exclui unidade |
| POST, GET | `/salas` | Cadastra e lista salas |
| GET | `/salas/disponiveis?inicio=...&fim=...&capacidade=...` | Consulta salas livres no período |
| GET | `/salas/{id}` | Consulta sala |
| PATCH, DELETE | `/salas/{id}` | Atualiza ou exclui sala |
| GET | `/salas/{id}/reservas?inicio=...&fim=...` | Lista reservas da sala; período opcional |
| POST, GET | `/clientes` | Cadastra e lista clientes |
| GET | `/clientes/{id}` | Consulta cliente |
| PATCH, DELETE | `/clientes/{id}` | Atualiza ou exclui cliente |
| GET | `/clientes/{id}/reservas` | Lista reservas do cliente |
| POST, GET | `/reservas` | Cria reserva (exige `Idempotency-Key`) e lista reservas |
| GET | `/reservas/{id}` | Consulta detalhes com sala, unidade e cliente |
| PATCH | `/reservas/{id}` | Atualiza dados da reserva |
| PATCH | `/reservas/{id}/cancelar` | Cancela reserva agendada |
| DELETE | `/reservas/{id}` | Exclui reserva |
| GET | `/relatorios/utilizacao-salas?inicio=...&fim=...` | Relatório de reservas realizadas por sala |

Reservas `AGENDADA` e `REALIZADA` bloqueiam períodos sobrepostos. A criação usa uma transação com bloqueio pessimista da sala, valida capacidade e idempotência. Repetir a mesma chave retorna a reserva existente com `200`; uma nova reserva é criada com `201`.

## Collection do Insomnia

Importe `insomnia/WorkHub_Insomnia_Collection.json` no Insomnia. A collection contém as rotas da API organizadas por recurso e usa `http://localhost:8000` como base. Para executar o POST de reserva, envie o header `Idempotency-Key`. Também há cinco chamadas de demonstração compatíveis com a extensão REST Client do VS Code em `tests/workhub.http`.

## Concorrência

Com `docker compose up` ativo, o script padrão de biblioteca do Python verifica dez criações simultâneas para a mesma sala e horário:

```sh
python tests/concurrency.py

```

O resultado esperado é uma criação (`201`), nove conflitos (`409`) e uma repetição idempotente (`200`). O script grava duas reservas de demonstração no banco.

## Scripts do banco

`database/schema.sql` cria as tabelas, índices, constraints e relacionamentos. `database/seed.sql` insere duas unidades, quatro salas, três clientes e reservas com status `REALIZADA`, `AGENDADA` e `CANCELADA`. O container MySQL executa ambos automaticamente na primeira inicialização do volume.

```[cite: 6]

```
