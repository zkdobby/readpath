"""Readpath validator: build documents with a known reading path, send them untagged, score what comes back.

    python -m neurons.validator --wallet bitnet_owner --hotkey rp_validator --netuid N

Each round samples miners, builds one fresh task per miner from a secret seed, sends it signed, scores the
returned file in a sandbox against the truth and against the free baseline on the same file, and updates
each miner's moving average of ``score - baseline``. Weights go on chain every ``--weights-every`` blocks
(commit-reveal is chosen by the SDK when the subnet enables it). State for the dashboard is written
atomically to ``--state``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import random
import secrets
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from readpath import SPEC_VERSION, limits, protocol, sandbox
from readpath.docgen import make_task
from readpath.score import score
from readpath.taggers import baseline
from readpath.weights import Book

log = logging.getLogger("readpath.validator")
KEEP_TASKS = 24


@dataclass
class Target:
    uid: int
    hotkey: str
    url: str


def task_seed(secret: bytes, round_no: int, uid: int) -> int:
    h = hashlib.sha256(secret + round_no.to_bytes(8, "big") + uid.to_bytes(4, "big")).digest()
    return int.from_bytes(h[:8], "big")


def load_secret(state: Path) -> bytes:
    p = state / "secret.bin"
    if p.exists():
        if (p.stat().st_mode & 0o077) != 0:
            raise SystemExit(f"{p} must be mode 600")
        return p.read_bytes()
    state.mkdir(parents=True, exist_ok=True)
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(secrets.token_bytes(32))
    return p.read_bytes()


def write_json(path: Path, data) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=1, sort_keys=True))
    os.replace(tmp, path)


def _score_job(orig: bytes, out: bytes, truth: dict) -> dict:
    return score(orig, out, truth).as_dict()


def _baseline_job(orig: bytes, truth: dict) -> dict:
    return score(orig, baseline.tag(orig), truth).as_dict()


def query(wallet, target: Target, req: protocol.RemediateRequest, timeout: float) -> tuple[bytes | None, float, str]:
    import bittensor as bt
    import httpx

    body = req.body()
    headers = bt.http_auth.sign(wallet, method="POST", path=protocol.PATH, body=body, receiver_ss58=target.hotkey)
    headers["content-type"] = "application/json"
    t0 = time.monotonic()
    try:
        with httpx.Client(timeout=httpx.Timeout(timeout, connect=4.0), follow_redirects=False) as client:
            with client.stream("POST", target.url + protocol.PATH, content=body, headers=headers) as r:
                if r.status_code != 200:
                    return None, time.monotonic() - t0, f"http {r.status_code}"
                buf = bytearray()
                for chunk in r.iter_bytes():
                    buf += chunk
                    if len(buf) > limits.MAX_REQUEST_BYTES:
                        return None, time.monotonic() - t0, "response too large"
        resp = protocol.RemediateResponse.parse(bytes(buf), req.task_id)
        return resp.pdf, time.monotonic() - t0, resp.strategy
    except protocol.ProtocolError as exc:
        return None, time.monotonic() - t0, f"protocol: {exc}"
    except Exception as exc:
        return None, time.monotonic() - t0, f"network: {type(exc).__name__}"


class Validator:
    def __init__(self, wallet, state: Path, sample: int = 8, max_pages: int = 3):
        self.wallet = wallet
        self.state = state
        self.secret = load_secret(state)
        self.sample = sample
        self.max_pages = max_pages
        self.round = 0
        self.book = Book()
        self.recent: list[dict] = []
        self.weights_log: list[dict] = []
        self.tasks_dir = state / "tasks"
        self.tasks_dir.mkdir(parents=True, exist_ok=True)
        saved = state / "book.json"
        if saved.exists():
            try:
                d = json.loads(saved.read_text())
                self.book = Book.from_json(d.get("miners", {}))
                self.round = int(d.get("round", 0))
                self.recent = list(d.get("recent", []))[-60:]
                self.weights_log = list(d.get("weights_log", []))[-30:]
            except (ValueError, TypeError):
                log.warning("could not read saved state; starting fresh")

    def one(self, target: Target, block: int) -> dict:
        seed = task_seed(self.secret, self.round, target.uid)
        rng = random.Random(seed)
        task = make_task(seed, max_pages=rng.choice([p for p in (1, 2, 2, 3) if p <= self.max_pages]))
        task_id = hashlib.sha256(seed.to_bytes(8, "big") + self.secret[:4]).hexdigest()[:24]
        req = protocol.RemediateRequest(task_id, task.pdf, "en-US", int(limits.MINER_TIMEOUT_S * 1000))
        out, latency, note = query(self.wallet, target, req, limits.MINER_TIMEOUT_S)
        try:
            base = sandbox.run(_baseline_job, task.pdf, task.truth)
        except Exception as exc:
            log.error("baseline failed on our own task: %s", exc)
            base = {"score": 0.0}
        if out is None:
            rep = {"gate": False, "reason": note, "score": 0.0, "parts": {}, "checks": {}}
            strategy = ""
        else:
            strategy = note
            try:
                rep = sandbox.run(_score_job, task.pdf, out, task.truth)
            except Exception as exc:
                rep = {"gate": False, "reason": f"scoring: {exc}"[:120], "score": 0.0, "parts": {}, "checks": {}}
        st = self.book.update(target.uid, target.hotkey, rep["score"], base["score"], latency, block, strategy)
        row = {"task_id": task_id, "round": self.round, "block": block, "uid": target.uid, "hotkey": target.hotkey,
               "kind": task.truth["kind"], "pages": task.truth["pages"], "columns": task.truth["columns"],
               "modes": task.truth["modes"], "score": rep["score"], "baseline": base["score"],
               "gate": rep["gate"], "reason": rep["reason"], "parts": rep.get("parts", {}),
               "latency": round(latency, 3), "strategy": strategy, "ema": round(st.ema, 5), "at": int(time.time())}
        (self.tasks_dir / f"{task_id}.in.pdf").write_bytes(task.pdf)
        if out is not None:
            (self.tasks_dir / f"{task_id}.out.pdf").write_bytes(out)
        write_json(self.tasks_dir / f"{task_id}.json", {**row, "truth": task.truth})
        return row

    def run_round(self, targets: list[Target], block: int) -> list[dict]:
        self.round += 1
        rng = random.Random(task_seed(self.secret, self.round, 0xFFFF))
        chosen = rng.sample(targets, min(self.sample, len(targets)))
        with ThreadPoolExecutor(max_workers=max(1, len(chosen))) as pool:
            rows = list(pool.map(lambda t: self.one(t, block), chosen))
        self.recent = (self.recent + rows)[-60:]
        self._prune()
        return rows

    def _prune(self) -> None:
        files = sorted(self.tasks_dir.glob("*.json"), key=lambda p: p.stat().st_mtime)
        for p in files[:-KEEP_TASKS]:
            stem = p.name[: -len(".json")]
            for suffix in (".json", ".in.pdf", ".out.pdf"):
                (self.tasks_dir / f"{stem}{suffix}").unlink(missing_ok=True)

    def save(self, extra: dict) -> None:
        data = {"spec": SPEC_VERSION, "round": self.round, "miners": self.book.to_json(), "recent": self.recent,
                "weights_log": self.weights_log, "updated_at": int(time.time()), **extra}
        write_json(self.state / "book.json", data)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--wallet", required=True)
    ap.add_argument("--hotkey", required=True)
    ap.add_argument("--netuid", type=int, default=0)
    ap.add_argument("--network", default="test")
    ap.add_argument("--state", default="state/validator")
    ap.add_argument("--sample", type=int, default=8)
    ap.add_argument("--interval", type=float, default=60.0, help="seconds between rounds")
    ap.add_argument("--weights-every", type=int, default=120, help="blocks between weight updates")
    ap.add_argument("--target", action="append", default=[],
                    help="offline mode: uid,hotkey,url (repeat); skips the chain entirely")
    ap.add_argument("--rounds", type=int, default=0, help="stop after this many rounds (0 = forever)")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")

    import bittensor as bt

    from readpath import chain

    wallet = bt.Wallet(name=args.wallet, hotkey=args.hotkey)
    me = wallet.hotkey.ss58_address
    v = Validator(wallet, Path(args.state), sample=args.sample)
    last_weights = 0
    offline = [Target(int(u), h, url) for u, h, url in (t.split(",", 2) for t in args.target)]
    while True:
        extra: dict = {"validator": me, "netuid": args.netuid, "network": args.network if not offline else "offline"}
        if offline:
            block = v.round
            targets = offline
            owner_uid = 0
        else:
            sub = bt.Subtensor(args.network)
            snap = chain.snapshot(sub, args.netuid)
            block = snap.block
            targets = [Target(p.uid, p.hotkey, protocol.axon_url(p.ip, p.port)) for p in snap.peers
                       if p.ip and p.port and p.hotkey != me]
            owner_uid = next((p.uid for p in snap.peers if p.hotkey == snap.owner_hotkey), 0)
            extra["block"] = block
            extra["neurons"] = [{"uid": p.uid, "hotkey": p.hotkey, "stake": p.stake, "validator": p.validator_permit,
                                 "incentive": p.incentive, "serving": bool(p.ip and p.port)} for p in snap.peers]
        if targets:
            rows = v.run_round(targets, block)
            for r in rows:
                log.info("round %d uid %d score %.3f baseline %.3f gate %s %s", v.round, r["uid"], r["score"],
                         r["baseline"], r["gate"], r["reason"])
        else:
            log.info("no serving miners yet")
        if not offline and block - last_weights >= args.weights_every and v.book.miners:
            live = {t.uid for t in targets}
            w = v.book.weights(owner_uid, live)
            try:
                res = chain.set_weights(args.netuid, w, args.wallet, args.hotkey, args.network)
                ok = bool(getattr(res, "success", True))
                v.weights_log.append({"block": block, "weights": {str(k): round(x, 5) for k, x in w.items()},
                                      "ok": ok, "hash": str(getattr(res, "block_hash", "") or "")[:80]})
                last_weights = block
                log.info("set_weights %s ok=%s", w, ok)
            except Exception as exc:
                v.weights_log.append({"block": block, "weights": {str(k): round(x, 5) for k, x in w.items()},
                                      "ok": False, "error": str(exc)[:160]})
                log.warning("set_weights failed: %s", exc)
        v.save(extra)
        if args.rounds and v.round >= args.rounds:
            break
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
