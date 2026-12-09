"""Persistance transactionnelle SQLite/PostgreSQL, exclusivement démonstration."""

import json
import secrets
import time
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from sqlalchemy import (
    JSON,
    Column,
    Float,
    MetaData,
    String,
    Table,
    create_engine,
    insert,
    select,
    update,
)

from maintidoc.core.errors import Forbidden, NotFound
from maintidoc.security.auth import Principal

metadata = MetaData()
equipment = Table(
    "demo_equipment",
    metadata,
    Column("id", String(80), primary_key=True),
    Column("group_name", String(80), nullable=False),
    Column("data", JSON, nullable=False),
)
drafts = Table(
    "ticket_drafts",
    metadata,
    Column("id", String(64), primary_key=True),
    Column("owner", String(200), nullable=False),
    Column("data", JSON, nullable=False),
    Column("digest", String(64), nullable=False),
    Column("status", String(30), nullable=False),
    Column("expires", Float, nullable=False),
    Column("approval_hash", String(64), unique=True),
)
tickets = Table(
    "demo_tickets",
    metadata,
    Column("id", String(64), primary_key=True),
    Column("draft_id", String(64), unique=True, nullable=False),
    Column("data", JSON, nullable=False),
)
flows = Table(
    "agent_workflows",
    metadata,
    Column("id", String(64), primary_key=True),
    Column("owner", String(200), nullable=False),
    Column("data", JSON, nullable=False),
)
audit = Table(
    "maintenance_audit",
    metadata,
    Column("id", String(64), primary_key=True),
    Column("data", JSON, nullable=False),
)


def digest_payload(payload):
    return sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


class MaintenanceStore:
    def __init__(self, url, ttl=900):
        if url.startswith("sqlite:///") and url != "sqlite:///:memory:":
            Path(url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(
            url,
            pool_pre_ping=True,
            **(
                {"connect_args": {"check_same_thread": False, "timeout": 20}}
                if url.startswith("sqlite")
                else {}
            ),
        )
        self.ttl = ttl
        metadata.create_all(self.engine)

    @contextmanager
    def transaction(self):
        with self.engine.connect() as connection:
            if self.engine.dialect.name == "sqlite":
                connection.exec_driver_sql("BEGIN IMMEDIATE")
            else:
                connection.begin()
            try:
                yield connection
                connection.commit()
            except BaseException:
                connection.rollback()
                raise

    def seed(self):
        """Ajout idempotent de deux équipements explicitement fictifs."""
        with self.transaction() as c:
            for eid, group in [("DEMO-P100", "pompes"), ("DEMO-C200", "compresseurs")]:
                if c.execute(select(equipment).where(equipment.c.id == eid)).first():
                    continue
                c.execute(
                    insert(equipment).values(
                        id=eid,
                        group_name=group,
                        data={
                            "equipment_id": eid,
                            "synthetic": True,
                            "history": [
                                {
                                    "date": "2026-01-15",
                                    "description": "DEMO FICTIVE : contrôle visuel de formation.",
                                }
                            ],
                        },
                    )
                )

    def authorize(self, c, eid, user: Principal):
        item = c.execute(select(equipment).where(equipment.c.id == eid)).mappings().first()
        if not item or not eid.startswith("DEMO-") or item["group_name"] not in user.groups:
            raise NotFound("Équipement de démonstration introuvable ou non autorisé.")
        if item["data"].get("synthetic") is not True:
            raise Forbidden("Les équipements réels sont interdits.")
        return item

    def list_equipment(self, user):
        with self.engine.connect() as c:
            return [
                r["data"]
                for r in c.execute(
                    select(equipment).where(equipment.c.group_name.in_(user.groups))
                ).mappings()
            ]

    def history(self, eid, user):
        with self.engine.connect() as c:
            return self.authorize(c, eid, user)["data"]

    def open_tickets(self, eid, user):
        with self.engine.connect() as c:
            self.authorize(c, eid, user)
            return [
                r["data"]
                for r in c.execute(select(tickets)).mappings()
                if r["data"]["equipment_id"] == eid
            ]

    def draft(self, payload, user):
        with self.transaction() as c:
            self.authorize(c, payload["equipment_id"], user)
            did = uuid4().hex
            c.execute(
                insert(drafts).values(
                    id=did,
                    owner=user.name,
                    data=payload,
                    digest=digest_payload(payload),
                    status="pending",
                    expires=time.time() + self.ttl,
                )
            )
            self.log(c, user, "draft_prepared", did)
        return self.get_draft(did, user)

    def _draft(self, c, did, user):
        row = (
            c.execute(select(drafts).where(drafts.c.id == did).with_for_update()).mappings().first()
        )
        if not row or row["owner"] != user.name:
            raise NotFound("Brouillon introuvable.")
        self.authorize(c, row["data"]["equipment_id"], user)
        if digest_payload(row["data"]) != row["digest"]:
            raise Forbidden("Brouillon altéré.")
        return row

    def get_draft(self, did, user):
        with self.engine.connect() as c:
            r = self._draft(c, did, user)
            return {
                "draft_id": did,
                **r["data"],
                "digest": r["digest"],
                "status": r["status"],
                "expires": r["expires"],
            }

    def approve(self, did, digest, user):
        with self.transaction() as c:
            row = self._draft(c, did, user)
            if row["digest"] != digest or row["status"] not in {"pending", "approved"}:
                raise Forbidden("Approbation invalide : contenu ou état modifié.")
            if row["expires"] < time.time():
                raise Forbidden("Brouillon expiré : préparer un nouveau brouillon.")
            token = secrets.token_urlsafe(32)
            c.execute(
                update(drafts)
                .where(drafts.c.id == did)
                .values(
                    status="approved",
                    approval_hash=sha256(token.encode()).hexdigest(),
                )
            )
            self.log(c, user, "explicit_approval", did)
            return token

    def ticket_for_draft(self, did, user):
        with self.engine.connect() as c:
            self._draft(c, did, user)
            row = c.execute(select(tickets).where(tickets.c.draft_id == did)).mappings().first()
            if not row:
                raise NotFound("Ticket introuvable.")
            return row["data"]

    def cancel(self, did, user):
        with self.transaction() as c:
            row = self._draft(c, did, user)
            if row["status"] == "created":
                raise Forbidden("Ticket déjà créé.")
            c.execute(
                update(drafts)
                .where(drafts.c.id == did)
                .values(
                    status="cancelled",
                    approval_hash=None,
                )
            )
            self.log(c, user, "cancelled", did)

    def create_ticket(self, equipment_id, title, description, approval_token, user):
        payload = {"equipment_id": equipment_id, "title": title, "description": description}
        with self.transaction() as c:
            self.authorize(c, equipment_id, user)
            row = (
                c.execute(
                    select(drafts)
                    .where(drafts.c.approval_hash == sha256(approval_token.encode()).hexdigest())
                    .with_for_update()
                )
                .mappings()
                .first()
            )
            if not row or row["owner"] != user.name or row["digest"] != digest_payload(payload):
                raise Forbidden("Approbation absente ou non liée à ce ticket et à cet utilisateur.")
            if digest_payload(row["data"]) != row["digest"]:
                raise Forbidden("Brouillon altéré.")
            # La même autorisation retourne le même ticket, même après expiration.
            existing = (
                c.execute(select(tickets).where(tickets.c.draft_id == row["id"])).mappings().first()
            )
            if existing:
                return existing["data"]
            if row["status"] != "approved" or row["expires"] < time.time():
                raise Forbidden("Approbation expirée ou annulée.")
            result = {
                **payload,
                "ticket_id": "DEMO-" + uuid4().hex,
                "synthetic": True,
                "status": "open",
                "created_by": user.name,
            }
            c.execute(
                insert(tickets).values(
                    id=result["ticket_id"],
                    draft_id=row["id"],
                    data=result,
                )
            )
            c.execute(update(drafts).where(drafts.c.id == row["id"]).values(status="created"))
            self.log(c, user, "ticket_created", row["id"])
            return result

    def log(self, c, user, action, reference):
        c.execute(
            insert(audit).values(
                id=uuid4().hex,
                data={
                    "user": user.name,
                    "action": action,
                    "reference": reference,
                    "at": time.time(),
                },
            )
        )

    def save_flow(self, fid, user, data):
        with self.transaction() as c:
            old = c.execute(select(flows).where(flows.c.id == fid)).mappings().first()
            if old and old["owner"] != user.name:
                raise NotFound("Workflow introuvable.")
            if old:
                c.execute(update(flows).where(flows.c.id == fid).values(data=data))
            else:
                c.execute(insert(flows).values(id=fid, owner=user.name, data=data))

    def load_flow(self, fid, user):
        with self.engine.connect() as c:
            row = c.execute(select(flows).where(flows.c.id == fid)).mappings().first()
            if not row or row["owner"] != user.name:
                raise NotFound("Workflow introuvable.")
            if not set(row["data"].get("authorized_groups", [])).issubset(user.groups):
                raise Forbidden("Les droits du workflow ont été révoqués.")
            return row["data"]

    def list_flows(self, user, limit=50):
        with self.engine.connect() as c:
            rows = list(c.execute(select(flows).where(flows.c.owner == user.name)).mappings())
        items = []
        for row in reversed(rows):
            data = row["data"]
            if not set(data.get("authorized_groups", [])).issubset(user.groups):
                continue
            request = data.get("request") or {}
            items.append(
                {
                    "workflow_id": row["id"],
                    "status": data.get("status"),
                    "intent": data.get("intent", []),
                    "question": request.get("question", ""),
                    "trace": data.get("trace", []),
                    "has_ticket": bool(data.get("ticket")),
                    "has_draft": bool(data.get("draft")),
                }
            )
            if limit is not None and len(items) >= limit:
                break
        return items

    def overview(self, user, catalog=None):
        equipment_items = self.list_equipment(user)
        ticket_count = 0
        open_count = 0
        for item in equipment_items:
            visible = self.open_tickets(item["equipment_id"], user)
            ticket_count += len(visible)
            open_count += sum(t.get("status") == "open" for t in visible)
        flows = self.list_flows(user, limit=None)
        return {
            "documents": len(catalog.list(user)) if catalog is not None else 0,
            "questions": sum(1 for item in flows if str(item.get("question", "")).strip()),
            "tickets": ticket_count,
            "tickets_created": ticket_count,
            "tickets_open": open_count,
            "equipment": len(equipment_items),
            "workflows": len(flows),
            "scope": "synthetic_equipment_only",
        }
