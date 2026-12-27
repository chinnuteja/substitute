"""Per-run SQLite ledger (plan 4.0 Day 3 step 5). Model-visible: it stores trajectories, never labels.

Every event is committed before the next call. One trial row per (run, company, model, arm, condition,
repetition), enforced by a UNIQUE key. Each execution of a trial is an attempt; events are keyed by
(trial, attempt, seq), so an interrupted attempt stays inspectable and a resume never duplicates a completed one.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

from .schema import canonical_json

TERMINAL = ("completed", "failed")
STATUSES = ("pending", "running", "completed", "failed", "infra_error", "uncertain", "awaiting_manual",
            "budget_stopped")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS trials (
    trial_id TEXT PRIMARY KEY, run_id TEXT NOT NULL, company_id TEXT NOT NULL, model TEXT NOT NULL,
    arm TEXT NOT NULL, condition TEXT NOT NULL, repetition INTEGER NOT NULL, ord INTEGER NOT NULL,
    status TEXT NOT NULL, attempt INTEGER NOT NULL DEFAULT 0, failure_kind TEXT, pick TEXT,
    answer TEXT, summary TEXT,
    UNIQUE (run_id, company_id, model, arm, condition, repetition));
CREATE TABLE IF NOT EXISTS events (
    trial_id TEXT NOT NULL, attempt INTEGER NOT NULL, seq INTEGER NOT NULL, kind TEXT NOT NULL,
    payload TEXT NOT NULL, PRIMARY KEY (trial_id, attempt, seq));
"""


class LedgerError(RuntimeError):
    """The ledger belongs to a different run configuration, or is inconsistent."""


def trial_id(run_id: str, company_id: str, model: str, arm: str, condition: str, repetition: int) -> str:
    h = hashlib.sha256(f"trial-v1|{run_id}|{company_id}|{model}|{arm}|{condition}|{repetition}".encode())
    return "t-" + h.hexdigest()[:12]


class Ledger:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(self.path), isolation_level=None)      # autocommit: each write is durable
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript(_SCHEMA)

    def close(self) -> None:
        self.db.close()

    # ---- run identity
    def get_meta(self, key: str) -> str | None:
        row = self.db.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return row[0] if row else None

    def bind(self, run_id: str, fingerprint: str, manifest: dict) -> bool:
        """Bind a new ledger to this run, or check a resumed one matches. Returns True when resuming."""
        have = self.get_meta("fingerprint")
        if have is None:
            self.db.execute("BEGIN")
            self.db.execute("INSERT INTO meta VALUES ('run_id', ?)", (run_id,))
            self.db.execute("INSERT INTO meta VALUES ('fingerprint', ?)", (fingerprint,))
            self.db.execute("INSERT INTO meta VALUES ('manifest', ?)", (canonical_json(manifest),))
            self.db.execute("COMMIT")
            return False
        if have != fingerprint or self.get_meta("run_id") != run_id:
            raise LedgerError("this run id already holds a run with a different configuration (fingerprint "
                              "mismatch); use a new --run-id")
        return True

    def manifest(self) -> dict:
        text = self.get_meta("manifest")
        return json.loads(text) if text else {}

    # ---- trials
    def ensure_trial(self, tid: str, run_id: str, company_id: str, model: str, arm: str, condition: str,
                     repetition: int, ord_: int) -> None:
        self.db.execute("INSERT OR IGNORE INTO trials (trial_id, run_id, company_id, model, arm, condition, "
                        "repetition, ord, status) VALUES (?,?,?,?,?,?,?,?, 'pending')",
                        (tid, run_id, company_id, model, arm, condition, repetition, ord_))

    def trial(self, tid: str) -> dict:
        cur = self.db.execute("SELECT * FROM trials WHERE trial_id=?", (tid,))
        row = cur.fetchone()
        if row is None:
            raise LedgerError(f"unknown trial {tid}")
        return self._row(cur, row)

    def trials(self) -> list[dict]:
        cur = self.db.execute("SELECT * FROM trials ORDER BY ord")
        return [self._row(cur, r) for r in cur.fetchall()]

    @staticmethod
    def _row(cur, row) -> dict:
        d = dict(zip([c[0] for c in cur.description], row))
        for k in ("answer", "summary"):
            d[k] = json.loads(d[k]) if d[k] else None
        return d

    def start_attempt(self, tid: str) -> int:
        self.db.execute("BEGIN IMMEDIATE")
        attempt, status = self.db.execute("SELECT attempt, status FROM trials WHERE trial_id=?", (tid,)).fetchone()
        if status in TERMINAL:
            self.db.execute("ROLLBACK")
            raise LedgerError(f"trial {tid} is already {status}; a finished trial is never run again")
        attempt += 1
        self.db.execute("UPDATE trials SET status='running', attempt=?, failure_kind=NULL, pick=NULL, answer=NULL, "
                        "summary=NULL WHERE trial_id=?", (attempt, tid))
        self.db.execute("COMMIT")
        return attempt

    def set_status(self, tid: str, status: str, *, failure_kind: str | None = None, pick: str | None = None,
                   answer: dict | None = None, summary: dict | None = None) -> None:
        if status not in STATUSES:
            raise ValueError(status)
        cur = self.trial(tid)
        if cur["status"] in TERMINAL and status != cur["status"]:
            raise LedgerError(f"trial {tid} is already {cur['status']}; terminal states never change")
        self.db.execute("UPDATE trials SET status=?, failure_kind=?, pick=?, answer=?, summary=? WHERE trial_id=?",
                        (status, failure_kind, pick, canonical_json(answer) if answer is not None else None,
                         canonical_json(summary) if summary is not None else None, tid))

    # ---- events
    def event(self, tid: str, attempt: int, kind: str, payload: dict) -> int:
        (seq,) = self.db.execute("SELECT COALESCE(MAX(seq), 0) + 1 FROM events WHERE trial_id=? AND attempt=?",
                                 (tid, attempt)).fetchone()
        self.db.execute("INSERT INTO events VALUES (?,?,?,?,?)", (tid, attempt, seq, kind, canonical_json(payload)))
        return seq

    def events(self, tid: str, attempt: int | None = None) -> list[dict]:
        q = "SELECT attempt, seq, kind, payload FROM events WHERE trial_id=?"
        args: tuple = (tid,)
        if attempt is not None:
            q += " AND attempt=?"
            args += (attempt,)
        rows = self.db.execute(q + " ORDER BY attempt, seq", args).fetchall()
        return [{"attempt": a, "seq": s, "kind": k, "payload": json.loads(p)} for a, s, k, p in rows]

    # ---- totals across every attempt (what was actually sent)
    def _awaiting(self) -> set:
        """(trial, attempt, turn) of requests that were only queued for a person (manual mode): never sent."""
        return {(t, a, json.loads(p)["turn"]) for t, a, p in
                self.db.execute("SELECT trial_id, attempt, payload FROM events WHERE kind='awaiting_manual'")}

    def model_requests(self) -> int:
        (n,) = self.db.execute("SELECT COUNT(*) FROM events WHERE kind='model_request'").fetchone()
        return n - len(self._awaiting())

    def model_spend(self) -> dict:
        """Model spend across every attempt. A request with no reply, or a reply of unknown cost, counts at
        its pre-request upper bound; if that bound is unknown too the total is unknown (None)."""
        bounds, costs = {}, {}
        for t, a, k, p in self.db.execute("SELECT trial_id, attempt, kind, payload FROM events "
                                          "WHERE kind IN ('model_request', 'model_reply')"):
            d = json.loads(p)
            (bounds if k == "model_request" else costs)[(t, a, d["turn"])] = d.get(
                "max_cost_micro_usd" if k == "model_request" else "cost_micro_usd")
        known, upper, unresolved = 0, 0, 0
        for key in self._awaiting():
            bounds.pop(key, None)
        for key, bound in bounds.items():
            cost = costs.get(key)
            if cost is not None:
                known += cost
                upper = None if upper is None else upper + cost
            else:
                unresolved += 1
                upper = None if (upper is None or bound is None) else upper + bound
        return {"known_micro_usd": known, "upper_bound_micro_usd": upper, "unresolved_requests": unresolved}

    def status_counts(self) -> dict:
        return {s: n for s, n in self.db.execute("SELECT status, COUNT(*) FROM trials GROUP BY status")}
