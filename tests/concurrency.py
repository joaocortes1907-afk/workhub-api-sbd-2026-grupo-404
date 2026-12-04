"""Verifica que reservas concorrentes da mesma sala não se sobrepõem."""

import json
import os
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone


BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000").rstrip("/")
SALA_ID = int(os.getenv("TEST_SALA_ID", "1"))
CLIENTE_ID = int(os.getenv("TEST_CLIENTE_ID", "1"))


def call_reservation(payload: dict, key: str) -> tuple[int, dict]:
    request = urllib.request.Request(
        f"{BASE_URL}/reservas",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Idempotency-Key": key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read())


def main() -> None:
    start = (datetime.now(timezone.utc) + timedelta(days=2, hours=5)).replace(tzinfo=None)
    end = start + timedelta(hours=1)
    start_text = start.strftime("%Y-%m-%d %H:%M:%S")
    end_text = end.strftime("%Y-%m-%d %H:%M:%S")
    payload = {
        "sala_id": SALA_ID,
        "cliente_id": CLIENTE_ID,
        "data_inicio": start_text,
        "data_fim": end_text,
        "qtd_participantes": 1,
    }
    suffix = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")
    with ThreadPoolExecutor(max_workers=10) as executor:
        results = list(executor.map(
            lambda i: call_reservation(payload, f"concurrency-{suffix}-{i}"), range(10)
        ))
    created = [item for item in results if item[0] == 201]
    conflicts = [item for item in results if item[0] == 409]
    if len(created) != 1 or len(conflicts) != 9:
        raise RuntimeError(f"Esperado 1 HTTP 201 e 9 HTTP 409; recebido {len(created)} e {len(conflicts)}: {results}")

    key = f"retry-{suffix}"
    retry_payload = {**payload, "data_inicio": end_text,
                     "data_fim": (end + timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S")}
    first_status, first = call_reservation(retry_payload, key)
    second_status, second = call_reservation(retry_payload, key)
    if first_status != 201 or second_status != 200 or first["id"] != second["id"]:
        raise RuntimeError(f"Teste idempotente falhou: primeiro={first_status}, segundo={second_status}")
    print(f"OK: 1 reserva criada, 9 conflitos e repetição idempotente HTTP 200 (ID {first['id']}).")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"FALHA: {exc}", file=sys.stderr)
        raise
