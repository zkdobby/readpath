"""Readpath miner: receives an untagged PDF from a validator, returns it tagged for screen readers.

    python -m neurons.miner --wallet bitnet_owner --hotkey rp_m_plus --netuid N --port 8901 --strategy plus

Requests are ``btauth/1`` signed. The miner answers only hotkeys that hold a validator permit on the subnet
(refreshed from the chain every few minutes) and only requests addressed to its own hotkey.
"""

from __future__ import annotations

import argparse
import asyncio
import ipaddress
import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI, Request, Response

from readpath import SPEC_VERSION, limits, protocol
from readpath.taggers import baseline, layout

log = logging.getLogger("readpath.miner")

STRATEGIES = {
    "naive": lambda pdf, lang: baseline.tag(pdf, lang=lang),
    "layout": lambda pdf, lang: layout.tag(pdf, lang=lang, features=frozenset({"columns", "lists", "join"})),
    "plus": lambda pdf, lang: layout.tag(pdf, lang=lang),
}


class Allow:
    """Validator hotkeys allowed to call this miner, refreshed from the metagraph."""

    def __init__(self, static: set[str] | None = None):
        self.static = set(static or ())
        self.hotkeys: set[str] = set()
        self.updated = 0.0
        self.lock = threading.Lock()

    def ok(self, hotkey: str) -> bool:
        with self.lock:
            return hotkey in self.hotkeys or hotkey in self.static

    def set(self, hotkeys: set[str]) -> None:
        with self.lock:
            self.hotkeys = set(hotkeys)
            self.updated = time.time()


def build_app(hotkey_ss58: str, strategy: str, allow: Allow, workers: int = 2):
    import bittensor as bt

    app = FastAPI(title="Readpath miner", docs_url=None, redoc_url=None, openapi_url=None)
    pool = ThreadPoolExecutor(max_workers=workers)
    nonces = bt.http_auth.InMemoryNonceStore()
    tagger = STRATEGIES[strategy]
    stats = {"served": 0, "rejected": 0, "started": time.time()}

    @app.get("/health")
    def health():
        return {"ok": True, "hotkey": hotkey_ss58, "strategy": strategy, "served": stats["served"],
                "validators": len(allow.hotkeys), "spec": SPEC_VERSION}

    @app.post(protocol.PATH)
    async def remediate(request: Request):
        size = int(request.headers.get("content-length") or 0)
        if size > limits.MAX_REQUEST_BYTES:
            stats["rejected"] += 1
            return Response(status_code=413)
        raw = await request.body()
        if len(raw) > limits.MAX_REQUEST_BYTES:
            return Response(status_code=413)
        try:
            caller = bt.http_auth.verify(dict(request.headers), raw, method="POST", path=protocol.PATH,
                                         self_hotkey_ss58=hotkey_ss58, expected_crypto_type=bt.CRYPTO_SR25519,
                                         nonce_store=nonces)
        except Exception:
            stats["rejected"] += 1
            return Response(status_code=401)
        if not allow.ok(caller.hotkey_ss58):
            stats["rejected"] += 1
            return Response(status_code=403)
        try:
            req = protocol.RemediateRequest.parse(raw)
        except protocol.ProtocolError as exc:
            return Response(content=str(exc), status_code=400)
        loop = asyncio.get_running_loop()
        budget = min(req.deadline_ms / 1000.0, limits.MINER_TIMEOUT_S) - 1.0
        try:
            out = await asyncio.wait_for(loop.run_in_executor(pool, tagger, req.pdf, req.lang), timeout=budget)
        except TimeoutError:
            return Response(status_code=504)
        except Exception as exc:
            log.warning("tagging failed: %s", type(exc).__name__)
            return Response(status_code=422)
        stats["served"] += 1
        body = protocol.RemediateResponse(req.task_id, out, f"readpath-{strategy}").body()
        return Response(content=body, media_type="application/json")

    return app


def refresh_allow(allow: Allow, network: str, netuid: int, every: float = 240.0) -> None:
    from readpath import chain

    def loop():
        import bittensor as bt
        while True:
            try:
                snap = chain.snapshot(bt.Subtensor(network), netuid)
                allow.set(snap.validators())
                log.info("allowlist %d validators at block %d", len(allow.hotkeys), snap.block)
            except Exception as exc:
                log.warning("metagraph refresh failed: %s", exc)
            time.sleep(every)

    threading.Thread(target=loop, daemon=True).start()


def local_address() -> str:
    """The address of the interface that carries the default route (no packet is sent)."""
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sk:
        sk.connect(("192.0.2.1", 9))  # TEST-NET-1, never routed anywhere
        return sk.getsockname()[0]


def keep_served(network: str, wallet, netuid: int, port: int, every: float = 1800.0) -> None:
    """Publish this machine's address on chain, and again whenever it changes."""
    from readpath import chain

    def loop():
        import bittensor as bt
        last = None
        while True:
            try:
                ip = local_address()
                if ip != last:
                    res = chain.serve_axon(bt.Subtensor(network), wallet, netuid, ip, port)
                    ok = bool(getattr(res, "success", False))
                    log.info("serve_axon %s:%d ok=%s", ip, port, ok)
                    if ok:
                        last = ip
            except Exception as exc:
                log.warning("serve_axon failed: %s", exc)
            time.sleep(every if last else 120.0)

    threading.Thread(target=loop, daemon=True).start()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--wallet", required=True)
    ap.add_argument("--hotkey", required=True)
    ap.add_argument("--netuid", type=int, default=0, help="0 = no chain (local tests with --allow)")
    ap.add_argument("--network", default="test")
    ap.add_argument("--port", type=int, default=8901)
    ap.add_argument("--bind", default="0.0.0.0", help="listen address (:: for IPv6 only)")
    ap.add_argument("--strategy", choices=sorted(STRATEGIES), default="plus")
    ap.add_argument("--external-ip", default=None, help="address to publish on chain (IPv4 or IPv6, or auto)")
    ap.add_argument("--serve", action="store_true", help="publish ip:port on chain before serving")
    ap.add_argument("--allow", action="append", default=[], help="extra validator hotkey to accept (local tests)")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")

    import bittensor as bt
    import uvicorn

    from readpath import chain

    wallet = bt.Wallet(name=args.wallet, hotkey=args.hotkey)
    me = wallet.hotkey.ss58_address
    if args.serve:
        ip = args.external_ip
        if not ip:
            raise SystemExit("--serve needs --external-ip")
        if ip == "auto":
            keep_served(args.network, wallet, args.netuid, args.port)
        else:
            ipaddress.ip_address(ip)
            res = chain.serve_axon(bt.Subtensor(args.network), wallet, args.netuid, ip, args.port)
            log.info("serve_axon %s:%d -> %s", ip, args.port, getattr(res, "success", res))
    allow = Allow(set(args.allow))
    if args.netuid:
        refresh_allow(allow, args.network, args.netuid)
    app = build_app(me, args.strategy, allow)
    log.info("miner %s strategy %s on [%s]:%d", me, args.strategy, args.bind, args.port)
    uvicorn.run(app, host=args.bind, port=args.port, log_level="warning", limit_concurrency=16,
                timeout_keep_alive=5)


if __name__ == "__main__":
    main()
