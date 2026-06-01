# AWS SQS Request Manager

Aplicação web para envio e acompanhamento de requisições utilizando **AWS SQS**, **Python**, **PostgreSQL**, **Docker** e **K3S**.

O sistema permite cadastrar uma requisição pela interface web e acompanhar a alteração do status:

```text
PENDENTE → PROCESSANDO → CONCLUÍDA
```

A API registra a requisição no PostgreSQL e envia uma mensagem para a fila SQS. Um worker Python consome essa mensagem, processa a solicitação e atualiza o status apresentado na tela.

---

## Arquitetura

```text
Navegador
   |
   v
Aplicação Web Flask
   |                     |
   | INSERT              | SendMessage
   v                     v
PostgreSQL            AWS SQS
                         |
                         | ReceiveMessage
                         v
                    Worker Python
                         |
                         | UPDATE
                         v
                    PostgreSQL
```

No ambiente AWS, a aplicação pode ser executada em um cluster K3S distribuído entre instâncias EC2 em zonas de disponibilidade diferentes.

---

## Estrutura do projeto

```text
sqs-request-manager/
│
├── web/
│   ├── app.py
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── templates/
│   │   └── index.html
│   └── static/
│       ├── style.css
│       └── script.js
│
├── worker/
│   ├── worker.py
│   ├── requirements.txt
│   └── Dockerfile
│
├── k8s/
│   ├── namespace.yaml
│   ├── postgres.yaml
│   ├── web.yaml
│   ├── worker.yaml
│   └── configmap.example.yaml
│
├── .gitignore
└── README.md
```

---

# 1. Pré-requisitos

Antes de iniciar, instale:

- Git
- Docker
- Conta no Docker Hub
- Acesso ao AWS Academy Learner Lab
- Cluster K3S já configurado
- `kubectl` funcionando no servidor principal

Teste o cluster:

```bash
kubectl get nodes
```

Os nós devem aparecer como `Ready`.

---

# 2. Segurança

## Não envie credenciais para o GitHub

Nunca adicione no repositório:

```text
AWS_ACCESS_KEY_ID
AWS_SECRET_ACCESS_KEY
AWS_SESSION_TOKEN
Senhas do PostgreSQL
Arquivos .env reais
Arquivos YAML com credenciais preenchidas
Chaves .pem
```

No AWS Academy, as credenciais são temporárias. Além da Access Key e da Secret Key, também é obrigatório utilizar:

```text
AWS_SESSION_TOKEN
```

As credenciais devem ser criadas diretamente no cluster Kubernetes por meio de `Secrets`.

## Arquivos que devem permanecer fora do Git

Adicione no arquivo `.gitignore`:

```gitignore
.env
.env.*
!.env.example

*.pem
*.key

aws-secret.yaml
postgres-secret.yaml
secrets.yaml

k8s/configmap.yaml

__pycache__/
*.pyc

.vscode/
.idea/
```

Antes de publicar o repositório, valide:

```bash
git status
```

Também pesquise por possíveis credenciais adicionadas por engano:

```bash
git grep -n "AWS_ACCESS_KEY_ID"
git grep -n "AWS_SECRET_ACCESS_KEY"
git grep -n "AWS_SESSION_TOKEN"
git grep -n "POSTGRES_PASSWORD"
```

Esses comandos não devem retornar valores reais.

---

# 3. Clonar o projeto

```bash
git clone https://github.com/SEU_USUARIO_GITHUB/sqs-request-manager.git
cd sqs-request-manager
```

Substitua:

```text
SEU_USUARIO_GITHUB
```

pelo seu usuário no GitHub.

---

# 4. Criar a fila SQS

No AWS Academy:

```text
AWS Academy Learner Lab
→ Start Lab
→ AWS Console
→ Amazon SQS
→ Create queue
```

Configure:

```text
Type: Standard
Name: fila-requisicoes
Receive message wait time: 20 seconds
Visibility timeout: 30 seconds
```

Depois de criar, copie a URL da fila.

Exemplo:

```text
https://sqs.us-east-1.amazonaws.com/123456789012/fila-requisicoes
```

A URL da fila será usada na configuração do Kubernetes.

---

# 5. Criar imagens Docker

Faça login no Docker Hub:

```bash
docker login
```

## Imagem da aplicação web

```bash
docker build -t SEU_USUARIO_DOCKERHUB/sqs-request-web:latest ./web
```

## Imagem do worker

```bash
docker build -t SEU_USUARIO_DOCKERHUB/sqs-request-worker:latest ./worker
```

Substitua:

```text
SEU_USUARIO_DOCKERHUB
```

pelo seu usuário no Docker Hub.

---

# 6. Enviar imagens para o Docker Hub

```bash
docker push SEU_USUARIO_DOCKERHUB/sqs-request-web:latest
docker push SEU_USUARIO_DOCKERHUB/sqs-request-worker:latest
```

Depois, confirme no Docker Hub se os dois repositórios foram criados:

```text
sqs-request-web
sqs-request-worker
```

---

# 7. Ajustar os manifests Kubernetes

Nos arquivos:

```text
k8s/web.yaml
k8s/worker.yaml
```

substitua:

```text
SEU_USUARIO_DOCKERHUB
```

pelo seu usuário real do Docker Hub.

Exemplo:

```yaml
image: jeankoerich/sqs-request-web:latest
```

e:

```yaml
image: jeankoerich/sqs-request-worker:latest
```

---

# 8. Configurar a URL da fila

Copie o arquivo de exemplo:

```bash
cp k8s/configmap.example.yaml k8s/configmap.yaml
```

Edite:

```bash
nano k8s/configmap.yaml
```

Informe a URL da fila:

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: sqs-config
  namespace: sqs-app
data:
  AWS_REGION: "us-east-1"
  SQS_QUEUE_URL: "URL_DA_SUA_FILA"
```

Exemplo:

```yaml
SQS_QUEUE_URL: "https://sqs.us-east-1.amazonaws.com/123456789012/fila-requisicoes"
```

O arquivo `k8s/configmap.yaml` não deve ser enviado ao GitHub.

---

# 9. Criar namespace

```bash
kubectl apply -f k8s/namespace.yaml
```

Confira:

```bash
kubectl get namespaces
```

---

# 10. Criar credenciais AWS Academy no cluster

No AWS Academy:

```text
AWS Academy Learner Lab
→ AWS Details
→ AWS CLI
→ Show
```

Copie:

```text
AWS_ACCESS_KEY_ID
AWS_SECRET_ACCESS_KEY
AWS_SESSION_TOKEN
```

Depois crie a Secret diretamente no cluster:

```bash
kubectl create secret generic aws-credentials \
  --namespace sqs-app \
  --from-literal=AWS_ACCESS_KEY_ID="SUA_ACCESS_KEY" \
  --from-literal=AWS_SECRET_ACCESS_KEY="SUA_SECRET_KEY" \
  --from-literal=AWS_SESSION_TOKEN="SEU_SESSION_TOKEN"
```

Não crie um arquivo YAML preenchido com essas credenciais dentro do projeto.

Confira apenas se a Secret foi criada:

```bash
kubectl get secrets -n sqs-app
```

Não use comandos que exibam os valores das credenciais na tela durante gravações ou apresentações.

---

# 11. Criar credenciais do PostgreSQL

Crie a Secret do banco diretamente no cluster:

```bash
kubectl create secret generic postgres-credentials \
  --namespace sqs-app \
  --from-literal=POSTGRES_DB="requisicoes_db" \
  --from-literal=POSTGRES_USER="postgres" \
  --from-literal=POSTGRES_PASSWORD="ALTERE_PARA_UMA_SENHA_FORTE"
```

Use uma senha diferente da senha de exemplo.

---

# 12. Aplicar configurações

```bash
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/postgres.yaml
kubectl apply -f k8s/web.yaml
kubectl apply -f k8s/worker.yaml
```

---

# 13. Verificar os pods

```bash
kubectl get pods -n sqs-app -o wide
```

Resultado esperado:

```text
postgres-...              Running
sqs-request-web-...       Running
sqs-request-worker-...    Running
```

Caso algum pod apresente erro:

```bash
kubectl describe pod NOME_DO_POD -n sqs-app
```

Para visualizar logs:

```bash
kubectl logs -f deployment/sqs-request-web -n sqs-app
kubectl logs -f deployment/sqs-request-worker -n sqs-app
```

---

# 14. Acessar a aplicação

A aplicação utiliza um Service do tipo `NodePort`.

Acesse:

```text
http://IP_PUBLICO_DA_INSTANCIA:30080
```

Exemplo:

```text
http://54.123.45.67:30080
```

Como o cluster possui múltiplas instâncias, também é possível testar utilizando o IP público dos outros nós.

---

# 15. Testar o processamento

Na tela:

1. Informe um título.
2. Informe uma descrição.
3. Selecione a prioridade.
4. Clique em **Enviar requisição**.

O registro deve aparecer inicialmente como:

```text
PENDENTE
```

Depois:

```text
PROCESSANDO
```

Por fim:

```text
CONCLUÍDA
```

O histórico permanece salvo no PostgreSQL mesmo depois que a mensagem é removida da fila SQS.

---

# 16. Atualizar a aplicação depois de alterar o código

Depois de modificar o projeto, gere novamente as imagens:

```bash
docker build -t SEU_USUARIO_DOCKERHUB/sqs-request-web:latest ./web
docker build -t SEU_USUARIO_DOCKERHUB/sqs-request-worker:latest ./worker
```

Envie para o Docker Hub:

```bash
docker push SEU_USUARIO_DOCKERHUB/sqs-request-web:latest
docker push SEU_USUARIO_DOCKERHUB/sqs-request-worker:latest
```

Reinicie os deployments:

```bash
kubectl rollout restart deployment/sqs-request-web -n sqs-app
kubectl rollout restart deployment/sqs-request-worker -n sqs-app
```

Acompanhe:

```bash
kubectl rollout status deployment/sqs-request-web -n sqs-app
kubectl rollout status deployment/sqs-request-worker -n sqs-app
```

---

# 17. Atualizar credenciais expiradas do AWS Academy

Quando as credenciais temporárias expirarem, podem aparecer erros como:

```text
ExpiredToken
InvalidClientTokenId
The security token included in the request is expired
```

Exclua a Secret antiga:

```bash
kubectl delete secret aws-credentials -n sqs-app
```

Crie novamente com os dados atualizados:

```bash
kubectl create secret generic aws-credentials \
  --namespace sqs-app \
  --from-literal=AWS_ACCESS_KEY_ID="NOVA_ACCESS_KEY" \
  --from-literal=AWS_SECRET_ACCESS_KEY="NOVA_SECRET_KEY" \
  --from-literal=AWS_SESSION_TOKEN="NOVO_SESSION_TOKEN"
```

Reinicie os deployments:

```bash
kubectl rollout restart deployment/sqs-request-web -n sqs-app
kubectl rollout restart deployment/sqs-request-worker -n sqs-app
```

---

# 18. Publicar o projeto no GitHub

Confira se não existem credenciais expostas:

```bash
git status
git grep -n "AWS_ACCESS_KEY_ID"
git grep -n "AWS_SECRET_ACCESS_KEY"
git grep -n "AWS_SESSION_TOKEN"
git grep -n "POSTGRES_PASSWORD"
```

Depois publique:

```bash
git init
git add .
git commit -m "feat: adiciona aplicação com AWS SQS, Docker e K3S"
git branch -M main
git remote add origin https://github.com/SEU_USUARIO_GITHUB/sqs-request-manager.git
git push -u origin main
```

---

# 19. Verificações de segurança antes do push

Antes de cada envio ao GitHub, confirme:

```text
[ ] Nenhuma Access Key foi incluída nos arquivos
[ ] Nenhuma Secret Key foi incluída nos arquivos
[ ] Nenhum Session Token foi incluído nos arquivos
[ ] Nenhuma chave .pem foi adicionada
[ ] Nenhuma senha real do PostgreSQL foi adicionada
[ ] Nenhum arquivo .env real foi adicionado
[ ] Arquivos de secrets estão listados no .gitignore
[ ] O comando git status foi revisado
```

---

# 20. Comandos úteis

## Listar nós

```bash
kubectl get nodes -o wide
```

## Listar pods

```bash
kubectl get pods -n sqs-app -o wide
```

## Listar serviços

```bash
kubectl get svc -n sqs-app
```

## Listar deployments

```bash
kubectl get deployments -n sqs-app
```

## Reiniciar aplicação web

```bash
kubectl rollout restart deployment/sqs-request-web -n sqs-app
```

## Reiniciar workers

```bash
kubectl rollout restart deployment/sqs-request-worker -n sqs-app
```

## Visualizar logs dos workers

```bash
kubectl logs -f deployment/sqs-request-worker -n sqs-app
```

---

# 21. Fluxo resumido

```text
Usuário envia uma requisição pela tela
        |
        v
Aplicação Flask grava no PostgreSQL
        |
        v
Aplicação envia mensagem para o AWS SQS
        |
        v
Worker Python consome a mensagem
        |
        v
Worker altera status para PROCESSANDO
        |
        v
Worker conclui a tarefa
        |
        v
Worker altera status para CONCLUÍDA
        |
        v
Mensagem é removida da fila SQS
```

---

## Tecnologias utilizadas

- AWS Academy Learner Lab
- Amazon SQS
- Amazon EC2
- Python
- Flask
- PostgreSQL
- Docker
- Docker Hub
- Kubernetes
- K3S
