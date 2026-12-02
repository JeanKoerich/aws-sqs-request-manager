# AWS SQS Request Manager

**Aplicação demonstrativa de mensageria assíncrona com Python, FastAPI, Amazon SQS e SQLite.**

A ideia é simples: uma API recebe uma mensagem, envia essa mensagem para uma fila na AWS e um processo em segundo plano a consome. Depois do processamento, a mensagem fica disponível em uma página web.

> Projeto acadêmico de Cloud Computing. A implementação atual usa **FastAPI e SQLite**. Não utiliza Flask nem PostgreSQL, e não inclui manifests de Kubernetes/K3s no repositório publicado.

## Como funciona

1. Um cliente envia um **nome** e uma **mensagem** para a API.
2. A API envia os dados para uma fila **Amazon SQS**.
3. Um **worker Python** consulta a fila e recebe a mensagem.
4. O worker grava a mensagem em **SQLite** e solicita a exclusão da mensagem da fila.
5. Uma página HTML consulta a API periodicamente e exibe as mensagens processadas.

```mermaid
flowchart LR
    A[Cliente HTTP / Swagger] -->|POST /mensagens| B[API FastAPI]
    B -->|Envia| C[Amazon SQS]
    C -->|Entrega| D[Worker Python]
    D -->|Grava| E[(SQLite)]
    D -->|Exclui após gravação| C
    E -->|Consulta| B
    B -->|GET /mensagens| F[Página web]
```

**Importante:** na versão atual, a API e o worker são executados dentro do mesmo processo Python. A confirmação de envio para o SQS não significa que a mensagem já foi processada.

## Tecnologias

| Tecnologia | Papel |
| --- | --- |
| Python 3.12 | Linguagem da aplicação |
| FastAPI | API HTTP e documentação interativa |
| Boto3 | Comunicação com o Amazon SQS |
| Amazon SQS | Fila de mensagens na AWS |
| SQLite | Armazenamento das mensagens recebidas |
| HTML + JavaScript | Interface de consulta |
| Docker | Empacotamento e execução |

## Executar localmente com Docker

### 1. Pré-requisitos

- Git e Docker instalados.
- Uma fila Amazon SQS previamente criada.
- Credenciais AWS válidas, com permissões para enviar, receber e excluir mensagens da fila.

O uso de serviços AWS pode gerar custos.

### 2. Clonar e configurar

No **PowerShell**:

```powershell
git clone https://github.com/Koerichj/aws-sqs-request-manager.git
cd aws-sqs-request-manager
Copy-Item .env.example .env
notepad .env
```

No `.env`, configure suas credenciais e a URL da fila:

```dotenv
AWS_ACCESS_KEY_ID=SUA_ACCESS_KEY
AWS_SECRET_ACCESS_KEY=SUA_SECRET_KEY
AWS_SESSION_TOKEN=SEU_SESSION_TOKEN
AWS_DEFAULT_REGION=us-east-1
SQS_QUEUE_URL=https://sqs.us-east-1.amazonaws.com/ID_DA_CONTA/NOME_DA_FILA
```

**Atenção:** `AWS_SESSION_TOKEN` é necessário para credenciais temporárias, como as do AWS Academy. O código consulta explicitamente `AWS_DEFAULT_REGION` (não apenas `AWS_REGION`, que aparece no arquivo de exemplo original). **Nunca publique seu `.env` ou as credenciais.**

### 3. Construir e iniciar

```powershell
docker build -t aws-sqs-request-manager:local .
docker volume create sqs-request-data

docker run --rm --name aws-sqs-request-manager `
  -p 8000:8000 `
  --env-file .env `
  -v sqs-request-data:/app/data `
  aws-sqs-request-manager:local
```

O Dockerfile executa a aplicação com um usuário não privilegiado e instala apenas distribuições Python binárias. O volume preserva o banco SQLite entre execuções. Pressione `Ctrl+C` para encerrar.

### 4. Testar

| URL | Função |
| --- | --- |
| `http://localhost:8000` | Página com mensagens processadas |
| `http://localhost:8000/docs` | Documentação interativa Swagger |
| `http://localhost:8000/status` | Status básico da API |
| `http://localhost:8000/mensagens` | Lista JSON de mensagens processadas |

Em `http://localhost:8000/docs`, abra **POST /mensagens**, clique em **Try it out** e envie:

```json
{
  "nome": "Teste de integração",
  "mensagem": "Mensagem enviada para processamento via SQS"
}
```

Ou envie diretamente pelo PowerShell:

```powershell
$body = @{
  nome = "Teste de integração"
  mensagem = "Mensagem enviada para processamento via SQS"
} | ConvertTo-Json

Invoke-RestMethod -Uri http://localhost:8000/mensagens `
  -Method Post -ContentType "application/json" -Body $body
```

**Resultado esperado:** a API confirma o envio e retorna um identificador do SQS. Após o worker consumir a mensagem, ela aparece na página inicial com o rótulo **Processada**. A página atualiza a lista periodicamente.

## Estrutura do repositório

```text
aws-sqs-request-manager/
├── app/
│   ├── main.py               # Endpoints FastAPI e inicialização do worker
│   ├── worker.py             # Recebimento e consumo das mensagens SQS
│   ├── database.py           # Persistência SQLite
│   └── templates/
│       └── index.html        # Página de mensagens processadas
├── data/
│   └── mensagens.db          # Arquivo de banco presente no repositório
├── Dockerfile
├── requirements.txt
├── .env.example
└── README.md
```

Por padrão, o SQLite em execução no container usa `/app/data/mensagens.db`. O arquivo `data/mensagens.db` do repositório não é copiado para a imagem pelo Dockerfile atual.

## Limitações e evolução

- A página mostra apenas mensagens **já processadas**. Os estados `PENDENTE → PROCESSANDO → CONCLUÍDA` mencionados na documentação antiga **não estão implementados** nesta versão.
- A API e o worker compartilham o mesmo processo; separar os serviços é uma melhoria futura.
- O banco possui identificador SQS único para reduzir registros duplicados, mas a solução não substitui uma estratégia completa de idempotência e recuperação de falhas.
- As dependências diretas estão fixadas em `requirements.txt`, porém não existe, na versão consultada, um lock completo com hashes das dependências transitivas.
- A presença de análise SonarCloud ou de um Dockerfile reforçado não comprova, isoladamente, testes de integração bem-sucedidos.

**Próximas melhorias:** testes automatizados com AWS simulada, pipeline de CI, cobertura, processamento separado, rastreamento de status e revisão do arquivo SQLite versionado.

---

**Autor:** Jean Koerich  
**Contexto:** projeto acadêmico de Cloud Computing, integração de sistemas e mensageria assíncrona.
