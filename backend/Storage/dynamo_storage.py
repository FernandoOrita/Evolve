"""Stockage DynamoDB (AWS ou DynamoDB Local).

Une table par type : <prefixe>agents, <prefixe>shifts, <prefixe>assignments, clé de partition « id ».
Chaque élément garde le document JSON tel quel dans l'attribut « data » : DynamoDB convertit les
nombres en Decimal, et le texte JSON évite ces conversions.
Les tables sont créées au démarrage si elles n'existent pas (mode facturation à la demande).
"""

from __future__ import annotations

import json
from typing import Any

import boto3

from Models import Assignment, Schedule

from .base import LoadAllStorage

COLLECTIONS = ("agents", "shifts", "assignments")


class DynamoStorage(LoadAllStorage):
    kind = "dynamodb"
    label = "DynamoDB"

    def __init__(self, region: str, table_prefix: str, endpoint_url: str | None = None) -> None:
        super().__init__()
        self.endpoint_url = endpoint_url
        self.region = region
        self.dynamodb = boto3.resource("dynamodb", region_name=region, endpoint_url=endpoint_url or None)
        self.tables = {name: self._ensure_table(f"{table_prefix}{name}") for name in COLLECTIONS}

    def _ensure_table(self, name: str):
        client = self.dynamodb.meta.client
        if name not in client.list_tables()["TableNames"]:
            client.create_table(
                TableName=name,
                KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
                AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}],
                BillingMode="PAY_PER_REQUEST",
            )
            client.get_waiter("table_exists").wait(TableName=name)
        return self.dynamodb.Table(name)

    def _scan(self, name: str) -> list[dict[str, Any]]:
        table = self.tables[name]
        items, kwargs = [], {}
        while True:   # un scan renvoie au plus 1 Mo : on suit la pagination
            page = table.scan(**kwargs)
            items.extend(page["Items"])
            if "LastEvaluatedKey" not in page:
                break
            kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]
        items.sort(key=lambda item: int(item["position"]))
        return items

    def load(self) -> Schedule:
        return Schedule.from_dict({name: [json.loads(i["data"]) for i in self._scan(name)] for name in COLLECTIONS})

    def add_assignment(self, assignment: Assignment) -> None:
        position = max((int(i["position"]) for i in self._scan("assignments")), default=-1) + 1
        self.tables["assignments"].put_item(
            Item={"id": assignment.id, "position": position, "data": json.dumps(assignment.to_dict())},
            ConditionExpression="attribute_not_exists(id)",   # n'écrase jamais une affectation existante
        )

    def replace_all(self, schedule: Schedule) -> None:
        data = schedule.to_dict()
        for name in COLLECTIONS:
            table = self.tables[name]
            with table.batch_writer() as batch:
                for item in self._scan(name):
                    batch.delete_item(Key={"id": item["id"]})
            with table.batch_writer() as batch:
                for i, doc in enumerate(data[name]):
                    batch.put_item(Item={"id": doc["id"], "position": i, "data": json.dumps(doc, ensure_ascii=False)})

    def is_empty(self) -> bool:
        return all(self.tables[n].scan(Limit=1, Select="COUNT")["Count"] == 0 for n in ("agents", "shifts"))

    def location(self) -> str:
        where = self.endpoint_url or f"AWS {self.region}"
        return f"{where} · tables {', '.join(t.name for t in self.tables.values())}"
