# Guia passo a passo: Painel da educação brasileira

Este guia leva você do zero até o projeto publicado: pipeline rodando com dados reais,
painel no ar, Airflow funcionando, versão em Power BI e atualização automática todo mês.
Tudo **sem gastar nada e sem cadastrar cartão de crédito**.

Os comandos estão no formato do **PowerShell do Windows**. Quando for diferente no
Linux, aparece logo abaixo.

Tempo estimado: 2 semanas, em ritmo tranquilo.

---

## Visão geral do que você vai construir

```
INEP (planilhas) → ingest → lake/bronze → load → DuckDB (raw) → dbt (staging → marts + testes)
                                                                      ↓
                                                         export → Parquet → Streamlit / Power BI
```

| Etapa | Arquivo | O que faz |
|---|---|---|
| ingest | `pipeline/ingest.py` | baixa os zips do INEP e guarda do jeito que vieram |
| load | `pipeline/load.py` | acha o cabeçalho da planilha e grava tudo como texto no DuckDB |
| transform | `transform/` (dbt) | converte tipos, transforma colunas em linhas, monta fato e dimensões e testa |
| export | `pipeline/export.py` | salva as tabelas finais em Parquet |
| painel | `dashboard/app.py` | lê os Parquet e mostra indicadores, evolução e ranking |

---

## Etapa 1. Instalar as ferramentas (1 hora)

Instale nesta ordem:

1. **Python 3.12**: https://www.python.org/downloads/
   Na primeira tela do instalador, **marque "Add python.exe to PATH"** antes de clicar em *Install Now*.
2. **Git**: https://git-scm.com/download/win (pode deixar todas as opções padrão).
3. **VS Code**: https://code.visualstudio.com/ . Depois de abrir, instale as extensões **Python** (Microsoft) e **dbt Power User** (opcional, ajuda a navegar nos modelos).
4. **Docker Desktop** (só para a etapa 8, Airflow e MinIO): https://www.docker.com/products/docker-desktop/ . É gratuito para uso pessoal.
5. **Power BI Desktop** (etapa 9): abra a **Microsoft Store**, procure "Power BI Desktop" e instale.

Confira se deu certo. Abra o **PowerShell** (menu Iniciar → "PowerShell") e rode:

```powershell
python --version     # deve mostrar Python 3.12.x
git --version
docker --version     # só se instalou o Docker
```

Se o `python` não for encontrado, reinstale o Python marcando a opção do PATH.

Configure seu nome no Git (uma vez só):

```powershell
git config --global user.name "Miguel Botelho"
git config --global user.email "miguelbotelho.dev@gmail.com"
```

> Use no Git o mesmo e-mail cadastrado em github.com/settings/emails, senão os commits não contam no seu perfil.

---

## Etapa 2. Criar o repositório e subir o projeto (20 min)

1. Descompacte o `painel-educacao.zip` numa pasta, por exemplo `C:\projetos\painel-educacao`.
2. Acesse **https://github.com/new**:
   - *Repository name*: `painel-educacao`
   - *Description*: `Pipeline e painel do IDEB por município: dbt, DuckDB, Airflow, Streamlit e Power BI`
   - Marque **Public**.
   - **Não** marque README, .gitignore nem licença (o projeto já tem).
   - Clique em **Create repository**.
3. No PowerShell, entre na pasta e envie o projeto:

```powershell
cd C:\projetos\painel-educacao
git init
git add .
git commit -m "Estrutura inicial do pipeline do IDEB"
git branch -M main
git remote add origin https://github.com/Bot-e-lho/painel-educacao.git
git push -u origin main
```

Na primeira vez, o Git abre uma janela para você entrar na sua conta do GitHub.

4. Abra **https://github.com/Bot-e-lho/painel-educacao/actions**. O workflow **CI** já vai estar rodando sozinho. Ele roda o pipeline com a amostra e todos os testes. Espere ficar verde (2 a 4 minutos).

---

## Etapa 3. Preparar o ambiente Python (15 min)

Ainda na pasta do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Se aparecer um erro de "execução de scripts desabilitada", rode uma vez e tente de novo:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

> Linux: `python3 -m venv .venv && source .venv/bin/activate`

Quando o ambiente está ativo, aparece `(.venv)` no começo da linha. **Ative sempre que abrir um PowerShell novo** para trabalhar no projeto.

Instale as dependências:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

No VS Code: `Ctrl + Shift + P` → **Python: Select Interpreter** → escolha o que tem `.venv`.

---

## Etapa 4. Rodar tudo com a amostra (15 min)

A amostra tem números **inventados** no mesmo formato das planilhas do INEP. Ela serve para você ver tudo funcionando antes de mexer com os dados reais.

```powershell
python scripts/gerar_amostra.py
python -m pipeline.run all --amostra
```

O que você deve ver no final:

```
=== ingest ===     (salva os arquivos em lake/bronze/...)
=== load ===       raw.ideb_municipios: 233 linhas no DuckDB
=== transform ===  Done. PASS=28 WARN=0 ERROR=0
=== export ===     fct_ideb -> fct_ideb.parquet (2309 linhas)
Pipeline concluído.
```

Rode também os testes do Python e o lint:

```powershell
pytest -q
ruff check .
```

Abra o painel:

```powershell
streamlit run dashboard/app.py
```

O navegador abre em **http://localhost:8501**. Mude etapa, rede, UF e município na barra da esquerda. Aparece um aviso amarelo dizendo que os dados são fictícios. Ele some quando você rodar com os dados reais. Para parar o painel, volte ao PowerShell e aperte `Ctrl + C`.

---

## Etapa 5. Entender o código (2 a 3 horas, a mais importante para a entrevista)

Leia os arquivos nesta ordem e confirme que você consegue explicar cada um com suas palavras.

1. **`config/fontes.yml`**: de onde vêm os dados.
2. **`pipeline/ingest.py`**: baixa com 3 tentativas e espera crescente entre elas, e guarda o zip original. Pergunta de entrevista: *"por que guardar o arquivo original?"* Resposta: para poder reprocessar sem baixar de novo e para ter rastreabilidade do que chegou.
3. **`pipeline/storage.py`**: a mesma classe salva numa pasta local ou num S3 (MinIO). Basta mudar uma variável de ambiente. É assim que o código fica pronto para a nuvem sem depender dela.
4. **`pipeline/load.py`**: o ponto mais interessante. As planilhas do INEP têm linhas de título antes do cabeçalho, e essa quantidade muda entre edições. O código **procura a linha que tem CO_MUNICIPIO** em vez de pular um número fixo de linhas, e descarta as notas de rodapé ficando só com linhas que têm código IBGE de 7 dígitos. Tudo entra como texto.
5. **`transform/models/staging/stg_ideb_municipios.sql`**: o coração do projeto.
   - `unpivot ... on columns('^VL_(OBSERVADO|...)_[0-9]{4}$')` transforma dezenas de colunas (uma por ano) em linhas.
   - `regexp_extract` separa a métrica e o ano do nome da coluna.
   - `try_cast(replace(valor, ',', '.') as double)` resolve a vírgula decimal e transforma "-" e "ND" em nulo.
   - Depois volta para uma coluna por métrica.
6. **`transform/models/marts/fct_ideb.sql`**: a tabela fato. Granularidade: **um município, uma rede, uma etapa, um ano**. Calcula se atingiu a meta e a variação desde a edição anterior com `lag()`, uma window function.
7. **`transform/models/marts/_marts.yml`** e **`transform/tests/`**: os testes de qualidade.
8. **`pipeline/run.py`**: junta tudo e chama o `dbt build`.
9. **`dashboard/app.py`**: o painel.

Veja o grafo de dependências do dbt, que rende um ótimo print para o README:

```powershell
$env:DUCKDB_PATH = "data/warehouse.duckdb"
dbt docs generate --project-dir transform --profiles-dir transform
dbt docs serve --project-dir transform --profiles-dir transform --port 8081
```

Abra **http://localhost:8081**, clique no ícone azul de grafo no canto inferior direito e tire um print. Salve como `docs/lineage.png`. Para parar: `Ctrl + C`.

Para consultar o banco direto, abra o Python e rode:

```powershell
python -c "import duckdb; c = duckdb.connect('data/warehouse.duckdb'); print(c.sql('select etapa, rede, ano, round(avg(ideb), 2) as ideb_medio from marts.fct_ideb group by all order by all limit 20'))"
```

---

## Etapa 6. Rodar com os dados reais do INEP (1 hora)

1. Abra a página oficial dos resultados do IDEB:
   **https://www.gov.br/inep/pt-br/areas-de-atuacao/pesquisas-estatisticas-e-indicadores/ideb/resultados**
2. Procure a seção de resultados por **município**. Há um arquivo para cada etapa: anos iniciais, anos finais e ensino médio.
3. Em cada link, clique com o **botão direito → Copiar endereço do link**.
4. Abra `config/fontes.yml` no VS Code e cole cada endereço no `url` da etapa correspondente. Salve.
5. Rode:

```powershell
python -m pipeline.run all
```

Os arquivos têm alguns MB e o download leva de 1 a 3 minutos.

**Se der erro no download:** o link mudou. Volte ao passo 3 e confira.

**Se der erro "Não encontrei a coluna CO_MUNICIPIO":** abra a planilha que ficou em `lake\bronze\...` no Excel e veja como a coluna do código do município se chama. Se o nome for diferente, troque o valor de `COLUNA_CHAVE` em `pipeline/load.py`.

**Se um teste do dbt falhar:** a mensagem diz qual teste e quantas linhas quebraram. Para ver as linhas:

```powershell
dbt test --project-dir transform --profiles-dir transform --store-failures
```

Ele grava as linhas problemáticas numa tabela no DuckDB, e você consulta como na etapa 5. Por exemplo: se aparecer uma rede nova, como "federal", ela já está prevista; se aparecer outra, acrescente em `_staging.yml`.

**Se o nome das colunas de métricas for diferente** (por exemplo, sem `VL_NOTA_MEDIA_`), abra a planilha, veja o padrão e ajuste a expressão dentro de `columns('...')` em `stg_ideb_municipios.sql`.

6. Abra o painel de novo (`streamlit run dashboard/app.py`). O aviso amarelo some e aparecem os 5.570 municípios.
7. Salve os dados reais no repositório. O painel online vai ler esses arquivos:

```powershell
git add data/marts config/fontes.yml
git commit -m "Dados reais do IDEB"
git push
```

Os arquivos Parquet ficam pequenos (poucos MB), então podem ir para o Git sem problema.

---

## Etapa 7. Publicar o painel no Streamlit Community Cloud (20 min, gratuito)

1. Acesse **https://share.streamlit.io** e clique em **Continue with GitHub**. Autorize o acesso.
2. Clique em **Create app** → **Deploy a public app from GitHub**.
3. Preencha:
   - *Repository*: `Bot-e-lho/painel-educacao`
   - *Branch*: `main`
   - *Main file path*: `dashboard/app.py`
   - *App URL*: escolha algo como `painel-ideb` (fica `painel-ideb.streamlit.app`).
4. Em **Advanced settings**, escolha **Python 3.12**. Clique em **Deploy**.
5. Espere de 3 a 5 minutos e teste o link.
6. Cole o link no README, no lugar de `_link do Streamlit aqui_`.

O app "dorme" se ninguém usar por alguns dias. No primeiro acesso, ele leva cerca de 1 minuto para acordar. Avise isso no README.

---

## Etapa 8. Airflow e MinIO com Docker (1 a 2 horas)

Esta etapa mostra que você sabe orquestrar com **Airflow** e usar um **data lake com API S3** (MinIO), sem custo.

1. Abra o **Docker Desktop** e espere aparecer "Engine running".
2. Na pasta do projeto:

```powershell
docker compose up -d --build
```

A primeira vez demora (5 a 10 minutos), porque baixa as imagens e instala as dependências.

3. Pegue a senha do Airflow:

```powershell
docker compose exec airflow cat /opt/airflow/standalone_admin_password.txt
```

4. Abra **http://localhost:8080** e entre com o usuário `admin` e essa senha.
5. Ative a DAG **painel_educacao** (chave à esquerda do nome) e clique em **▶ Trigger DAG**. O parâmetro `amostra` vem marcado. Desmarque para usar os dados reais.
6. Clique na execução e veja as 4 tarefas (ingest → load → transform → export) ficarem verdes. Clique numa tarefa → **Logs** para ver a saída. Tire um print do grafo para o README (`docs/airflow.png`).
7. Abra o MinIO em **http://localhost:9001** (usuário e senha `minioadmin`). No bucket **lake** estão os arquivos que a ingestão gravou. Esse é o seu data lake, com a mesma API do S3 da AWS.
8. Para desligar: `docker compose down`.

**Se a imagem do MinIO não baixar:** a empresa do MinIO mudou a forma de distribuir as imagens em 2025. Troque a linha `image:` do serviço `minio` no `docker-compose.yml` por `minio/minio:latest` e rode o `up` de novo. O MinIO é opcional: sem ele, o pipeline usa a pasta `lake/` local.

**Se o Airflow reclamar de permissão na pasta (Linux):** rode `echo "AIRFLOW_UID=$(id -u)" > .env` e suba de novo.

---

## Etapa 9. Versão em Power BI (2 a 3 horas)

Muitas vagas de BI pedem Power BI. Aqui você monta o mesmo painel nele.

1. Abra o **Power BI Desktop** → **Obter dados** → procure **Parquet** → **Conectar**.
2. No campo de URL, cole o caminho completo do arquivo, por exemplo `C:\projetos\painel-educacao\data\marts\fct_ideb.parquet`, e clique em **OK** → **Carregar**.
3. Repita para `dim_municipio`, `dim_rede` e `dim_etapa`.
4. Vá em **Exibição de modelo** (terceiro ícone à esquerda) e crie as relações, arrastando de uma coluna para a outra:
   - `fct_ideb[co_municipio]` → `dim_municipio[co_municipio]`
   - `fct_ideb[rede]` → `dim_rede[rede]`
   - `fct_ideb[etapa]` → `dim_etapa[etapa]`
   Todas de muitos para um, com filtro de direção única. Isso é o Star Schema na prática.
5. Crie as medidas DAX que estão em `powerbi/README.md`: **Página inicial → Nova medida**, cole uma por vez.
6. Monte a página:
   - **Segmentações** (slicers) de etapa, rede e UF.
   - **Cartões** com *IDEB edição mais recente*, *% que atingiu a meta* e *Municípios com IDEB*.
   - **Gráfico de linhas**: eixo `ano`, valor `IDEB médio`.
   - **Tabela**: município, IDEB e variação, ordenada pelo IDEB.
   - **Mapa** (opcional): `dim_municipio[no_municipio]` com a UF, colorido por IDEB.
7. Salve como `powerbi\painel_ideb.pbix`, tire um print e salve em `docs/powerbi.png`.
8. Publicar na web exige licença paga, então deixe só o arquivo `.pbix` e o print no repositório:

```powershell
git add powerbi docs
git commit -m "Painel em Power BI"
git push
```

---

## Etapa 10. Atualização automática mensal (10 min)

O arquivo `.github/workflows/atualizar-dados.yml` roda todo dia 5 do mês: baixa os dados, roda o pipeline com todos os testes e, se algo mudou, faz commit dos Parquet. O Streamlit percebe o commit e o painel se atualiza sozinho.

1. Acesse **https://github.com/Bot-e-lho/painel-educacao/settings/actions**.
2. Em **Workflow permissions**, marque **Read and write permissions** e clique em **Save**.
3. Vá em **Actions → Atualizar dados do INEP → Run workflow → Run workflow** para testar agora.
4. Se ficar verde e aparecer "Nenhum dado novo." no log, está tudo certo: os dados já estavam atualizados.

---

## Etapa 11. Deixar o repositório com cara de projeto profissional (1 hora)

1. Crie a pasta `docs` e coloque os prints:
   - `docs/painel.png`: o painel do Streamlit com dados reais (já está referenciado no README);
   - `docs/lineage.png`: o grafo do dbt (etapa 5);
   - `docs/airflow.png`: o grafo da DAG (etapa 8);
   - `docs/powerbi.png`: o Power BI (etapa 9).
2. Adicione no README, depois da seção "Arquitetura":

```markdown
![Linhagem do dbt](docs/lineage.png)
![DAG no Airflow](docs/airflow.png)
![Power BI](docs/powerbi.png)
```

3. No GitHub, na página do repositório, clique na engrenagem ao lado de **About** e preencha:
   - *Description*: a mesma da etapa 2;
   - *Website*: o link do Streamlit;
   - *Topics*: `dbt`, `duckdb`, `airflow`, `streamlit`, `power-bi`, `data-engineering`, `etl`, `inep`, `ideb`.
4. Fixe o repositório no seu perfil: **github.com/Bot-e-lho → Customize your pins**.

---

## Etapa 12. Atualizar o portfólio e o currículo (20 min)

No `index.html` do portfólio, procure `dados:` dentro de `PROJECTS` e troque:

```js
status: "pronto",
repo: "https://github.com/Bot-e-lho/painel-educacao",
demo: "https://painel-ideb.streamlit.app",   // o seu link
```

E a linha `stack:` por:

```js
stack: ["Python", "dbt", "DuckDB", "Airflow", "MinIO (S3)", "SQL", "Star Schema", "Streamlit", "Power BI", "GitHub Actions"]
```

No currículo, em **Projetos de Destaque**:

> **Painel da educação brasileira** | Python, dbt, DuckDB, Airflow, Power BI
> • Pipeline que ingere os resultados do IDEB de 5.570 municípios (INEP), modela em Star Schema com dbt e valida a qualidade com 21 testes automatizados.
> • Orquestração com Airflow e atualização mensal via GitHub Actions; painel público em Streamlit e versão em Power BI.

---

## Como explicar o projeto numa entrevista

Prepare respostas curtas para estas perguntas:

- **"Qual é a granularidade da tabela fato?"** Um município, uma rede, uma etapa e um ano. Escolhi essa porque é o nível em que o INEP divulga o IDEB.
- **"Por que DuckDB?"** O volume cabe num arquivo, as consultas analíticas são rápidas e não preciso manter um servidor. Se o volume crescer, o mesmo dbt roda em Postgres, BigQuery ou Databricks trocando só o adaptador.
- **"Como você garante a qualidade?"** Com 21 testes no dbt (chaves, integridade, valores aceitos e escala dos indicadores). O pipeline para se algum falhar, e o CI roda tudo a cada push.
- **"Qual foi a parte mais difícil?"** O formato das planilhas: cabeçalho em linha variável, vírgula decimal, "-" e "ND", e a série histórica em colunas. Resolvi procurando o cabeçalho pelo nome da coluna e fazendo o unpivot com expressão regular no dbt.
- **"O que é a rede pública?"** É a soma de estadual e municipal. Deixei marcado no modelo para ninguém somar de novo e contar em dobro.
- **"Se rodar duas vezes, duplica?"** Não. A carga substitui a tabela raw e o dbt recria os modelos, então o pipeline é idempotente.

---

## Próximos passos (opcionais, para depois)

1. **IDEB por escola**: o INEP publica o mesmo formato por escola. Acrescente as fontes em `config/fontes.yml`, crie `dim_escola` e um fato por escola.
2. **Censo Escolar**: cruze com número de matrículas e infraestrutura das escolas.
3. **Versão no Databricks**: reprocesse os mesmos dados com PySpark e Delta Lake no Databricks Free Edition (é o projeto 5 do plano).
