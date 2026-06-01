import json
import os
from contextlib import asynccontextmanager
from pathlib import Path

import boto3
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.database import initialize_database, list_messages
from app.worker import start_worker

BASE_DIR = Path(__file__).resolve().parent
INDEX_HTML = BASE_DIR / "templates" / "index.html"


class MessageRequest(BaseModel):
    nome: str = Field(min_length=1, max_length=100)
    mensagem: str = Field(min_length=1, max_length=500)


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    start_worker()
    yield


app = FastAPI(
    title="Sistema de Mensageria com AWS SQS",
    lifespan=lifespan,
)

region = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
queue_url = os.environ["SQS_QUEUE_URL"]
sqs = boto3.client("sqs", region_name=region)


@app.get("/")
def home():
    return FileResponse(INDEX_HTML)


@app.get("/status")
def status():
    return {"status": "Aplicação em execução"}


@app.post("/mensagens")
def send_message(payload: MessageRequest):
    response = sqs.send_message(
        QueueUrl=queue_url,
        MessageBody=json.dumps(payload.model_dump(), ensure_ascii=False),
    )

    return {
        "status": "Mensagem enviada para a fila",
        "message_id": response["MessageId"],
    }


@app.get("/mensagens")
def get_messages():
    return list_messages()
