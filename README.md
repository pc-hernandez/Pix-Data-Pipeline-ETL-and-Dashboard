# ETL de Estatísticas do Pix

Pipeline em Python que coleta dados públicos do Pix na API do Banco Central, trata esses dados, carrega em um banco PostgreSQL e alimenta um dashboard no Power BI.

> **Em reconstrução:** a extração já foi refeita. O tratamento, a carga e a execução automática descritos abaixo ainda estão sendo trazidos da versão anterior.


<!-- Adicione aqui o print do dashboard:
![Dashboard do Pix no Power BI](imagens/dashboard.png)
-->

## Como funciona

```mermaid
flowchart LR
    A[API do Banco Central] --> B[Extração<br/>requests]
    B --> C[Tratamento<br/>pandas]
    C --> D[(PostgreSQL<br/>Supabase)]
    D --> E[Dashboard<br/>Power BI]
```

1. **Extração** (`src/extract.py`): consulta as estatísticas do Pix dos últimos meses e tenta de novo quando a API falha.
2. **Tratamento** (`src/transform.py`): renomeia colunas, remove duplicados e linhas incompletas e ajusta datas e tipos.
3. **Carga** (`src/load.py`): grava no banco com upsert, para que executar de novo o mesmo mês não duplique registros.

O GitHub Actions está configurado para executar o pipeline todo dia 5 do mês.

## Tecnologias

- Python, pandas e requests
- PostgreSQL (Supabase)
- GitHub Actions
- Power BI

## Dados

A fonte é o endpoint `EstatisticasTransacoesPix`, dos [dados abertos do Banco Central](https://dadosabertos.bcb.gov.br/dataset/pix) ([documentação da API](https://olinda.bcb.gov.br/olinda/servico/Pix_DadosAbertos/versao/v1/documentacao)).

Cada linha é um grupo de transações, não uma transação individual:

| Informação | Colunas |
| --- | --- |
| Mês | `data_transacao` |
| Pessoa física ou jurídica | `pagador`, `receptor` |
| Região | `regiao_pagador`, `regiao_receptor` |
| Faixa de idade | `idade_pagador`, `idade_receptor` |
| Características do Pix | `forma_iniciacao`, `natureza_pix`, `finalidade` |
| Totais do grupo | `valor_pix`, `quantidade_pix` |

### Limitações

- **Volume:** cada execução busca até 100.000 linhas. Em dezembro de 2026, quatro meses de dados somavam cerca de 53 mil.
- **Defasagem:** o Banco Central pode levar até 3 meses para publicar os dados. Por isso, o pipeline pede tudo o que foi publicado a partir de 4 meses atrás, o que também recupera meses recentes que tenham faltado.
- **Cobertura:** a fonte não inclui transações liquidadas fora do SPI, ou seja, nos livros do próprio participante.

## Como executar

### Pré-requisitos

- Python 3.13 ou superior
- Conta no [Supabase](https://supabase.com)

### 1. Clonar o repositório

```bash
git clone https://github.com/pc-hernandez/Pix-Data-Pipeline-ETL-and-Dashboard.git
cd Pix-Data-Pipeline-ETL-and-Dashboard
```

### 2. Criar o ambiente e instalar as dependências

No Windows:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

No Linux ou macOS, ative o ambiente com `source .venv/bin/activate`.

### 3. Criar a tabela

No **SQL Editor** do Supabase, execute nesta ordem:

1. [`sql/create_table.sql`](sql/create_table.sql): cria a tabela.
2. [`sql/constraint.sql`](sql/constraint.sql): cria a chave única usada pelo upsert. Sem ela, a carga falha.

### 4. Configurar as credenciais

Crie um arquivo `.env` na raiz do projeto:

```env
SUPABASE_URL=url-do-seu-projeto
SUPABASE_KEY=sua-chave-service_role
```

A chave `service_role` dá acesso total ao banco. Nunca a publique; o `.env` já está no `.gitignore`.

### 5. Executar

```bash
python main.py
```

Depois, confira os registros na tabela `transacoes_pix`, pelo **Table Editor** do Supabase.

### 6. Conectar o Power BI

1. No Supabase, clique em **Connect** e escolha **Session pooler**.
2. Use o host, a porta e o usuário exibidos para criar uma conexão PostgreSQL no Power BI.
3. Depois de cada carga, atualize o conjunto de dados.

### Execução automática (opcional)

Para usar o GitHub Actions, cadastre `SUPABASE_URL` e `SUPABASE_KEY` em **Settings > Secrets and variables > Actions**. O workflow também pode ser iniciado manualmente na aba **Actions**.

## Estrutura

```text
├── .github/workflows/main.yml   # execução mensal
├── sql/                         # tabela, chave única e consulta de conferência
├── src/
│   ├── extract.py               # consulta à API
│   ├── transform.py             # tratamento dos dados
│   └── load.py                  # carga no banco
├── main.py                      # executa o pipeline
└── requirements.txt
```