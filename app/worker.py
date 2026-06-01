import json
import os
import threading
import time

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from app.database import save_message


def consume_messages():
    region = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
    queue_url = os.environ["SQS_QUEUE_URL"]

    sqs = boto3.client("sqs", region_name=region)

    while True:
        try:
            response = sqs.receive_message(
                QueueUrl=queue_url,
                MaxNumberOfMessages=10,
                WaitTimeSeconds=20,
                VisibilityTimeout=30,
            )

            for item in response.get("Messages", []):
                body = json.loads(item["Body"])

                save_message(
                    sqs_message_id=item["MessageId"],
                    nome=body.get("nome", "Sem nome"),
                    mensagem=body.get("mensagem", ""),
                )

                sqs.delete_message(
                    QueueUrl=queue_url,
                    ReceiptHandle=item["ReceiptHandle"],
                )

        except (BotoCoreError, ClientError, json.JSONDecodeError, KeyError) as error:
            print(f"Erro ao consumir mensagens: {error}", flush=True)
            time.sleep(5)


def start_worker():
    thread = threading.Thread(target=consume_messages, daemon=True)
    thread.start()
