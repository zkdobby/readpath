"""Wire protocol between validators and miners: hotkey-signed HTTP (``btauth/1``) with JSON bodies.

POST /v1/remediate
    request  {"spec": 1, "task_id": str, "pdf_b64": str, "lang": "en-US", "deadline_ms": int}
    response {"spec": 1, "task_id": str, "tagged_pdf_b64": str, "strategy": str}

Every request is signed by the validator hotkey for one miner hotkey (``receiver_ss58``) and verified by the
miner before any work; every field is checked against the ceilings in ``limits``.
"""

from __future__ import annotations

import base64
import binascii
import ipaddress
import json
import re
from dataclasses import dataclass

from . import SPEC_VERSION, limits

PATH = "/v1/remediate"
TASK_ID = re.compile(r"^[A-Za-z0-9_-]{8,64}$")
LANG = re.compile(r"^[A-Za-z]{2,3}(-[A-Za-z0-9]{1,8}){0,4}$")
STRATEGY = re.compile(r"^[A-Za-z0-9 ._+-]{0,40}$")


class ProtocolError(ValueError):
    pass


def b64_pdf(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def unb64_pdf(text: str) -> bytes:
    if not isinstance(text, str) or len(text) > limits.MAX_B64_CHARS:
        raise ProtocolError("pdf field too large or not a string")
    try:
        raw = base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError):
        raise ProtocolError("pdf field is not base64") from None
    if len(raw) > limits.MAX_PDF_BYTES or not raw.startswith(b"%PDF-"):
        raise ProtocolError("pdf field is not a pdf")
    return raw


@dataclass
class RemediateRequest:
    task_id: str
    pdf: bytes
    lang: str = "en-US"
    deadline_ms: int = int(limits.MINER_TIMEOUT_S * 1000)

    def body(self) -> bytes:
        return json.dumps({"spec": SPEC_VERSION, "task_id": self.task_id, "pdf_b64": b64_pdf(self.pdf),
                           "lang": self.lang, "deadline_ms": self.deadline_ms}, separators=(",", ":")).encode()

    @classmethod
    def parse(cls, raw: bytes) -> RemediateRequest:
        d = _load(raw)
        if d.get("spec") != SPEC_VERSION:
            raise ProtocolError("unsupported spec version")
        tid = d.get("task_id")
        if not isinstance(tid, str) or not TASK_ID.match(tid):
            raise ProtocolError("bad task_id")
        lang = d.get("lang", "en-US")
        if not isinstance(lang, str) or not LANG.match(lang):
            raise ProtocolError("bad lang")
        dl = d.get("deadline_ms", 25000)
        if not isinstance(dl, int) or isinstance(dl, bool) or not 1000 <= dl <= 120_000:
            raise ProtocolError("bad deadline_ms")
        return cls(tid, unb64_pdf(d.get("pdf_b64")), lang, dl)


@dataclass
class RemediateResponse:
    task_id: str
    pdf: bytes
    strategy: str = ""

    def body(self) -> bytes:
        return json.dumps({"spec": SPEC_VERSION, "task_id": self.task_id, "tagged_pdf_b64": b64_pdf(self.pdf),
                           "strategy": self.strategy[:40]}, separators=(",", ":")).encode()

    @classmethod
    def parse(cls, raw: bytes, task_id: str) -> RemediateResponse:
        d = _load(raw)
        if d.get("task_id") != task_id:
            raise ProtocolError("response is for another task")
        strategy = d.get("strategy", "")
        if not isinstance(strategy, str) or not STRATEGY.match(strategy):
            strategy = ""
        return cls(task_id, unb64_pdf(d.get("tagged_pdf_b64")), strategy)


def _load(raw: bytes) -> dict:
    if not isinstance(raw, (bytes, bytearray)) or len(raw) > limits.MAX_REQUEST_BYTES:
        raise ProtocolError("body too large")
    try:
        d = json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        raise ProtocolError("body is not JSON") from None
    if not isinstance(d, dict):
        raise ProtocolError("body is not an object")
    return d


def ip_to_str(ip: int, ip_type: int) -> str | None:
    """Chain axon info stores the address as an integer."""
    try:
        if ip_type == 6:
            return str(ipaddress.IPv6Address(int(ip)))
        if ip_type == 4:
            return str(ipaddress.IPv4Address(int(ip)))
    except (ValueError, ipaddress.AddressValueError):
        return None
    return None


def axon_url(ip: str, port: int) -> str:
    host = f"[{ip}]" if ":" in ip else ip
    return f"http://{host}:{int(port)}"
