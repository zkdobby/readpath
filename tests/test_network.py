# SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
"""Miner HTTP surface, protocol parsing, weights and the validator round, without the chain."""

import json

import bittensor as bt
import pytest
from fastapi.testclient import TestClient

from neurons.miner import Allow, build_app
from neurons.validator import task_seed
from readpath import limits, protocol
from readpath.docgen import make_task
from readpath.weights import MIN_TASKS, Book


@pytest.fixture(scope="module")
def keys(tmp_path_factory):
    path = tmp_path_factory.mktemp("wallets")
    val = bt.Wallet(name="t", hotkey="val", path=str(path))
    val.create_new_hotkey(n_words=12, use_password=False, overwrite=True, suppress=True)
    stranger = bt.Wallet(name="t", hotkey="stranger", path=str(path))
    stranger.create_new_hotkey(n_words=12, use_password=False, overwrite=True, suppress=True)
    miner = bt.Wallet(name="t", hotkey="miner", path=str(path))
    miner.create_new_hotkey(n_words=12, use_password=False, overwrite=True, suppress=True)
    return val, stranger, miner


@pytest.fixture(scope="module")
def client(keys):
    val, _, miner = keys
    app = build_app(miner.hotkey.ss58_address, "plus", Allow({val.hotkey.ss58_address}))
    return TestClient(app)


def _post(client, wallet, receiver, body):
    h = bt.http_auth.sign(wallet, method="POST", path=protocol.PATH, body=body, receiver_ss58=receiver)
    h["content-type"] = "application/json"
    return client.post(protocol.PATH, content=body, headers=h)


def test_signed_validator_gets_a_tagged_pdf(client, keys):
    val, _, miner = keys
    t = make_task(42, max_pages=1)
    body = protocol.RemediateRequest("task-00000001", t.pdf).body()
    r = _post(client, val, miner.hotkey.ss58_address, body)
    assert r.status_code == 200
    resp = protocol.RemediateResponse.parse(r.content, "task-00000001")
    assert resp.pdf.startswith(b"%PDF-") and resp.strategy == "readpath-plus"


def test_unsigned_request_is_refused(client):
    body = protocol.RemediateRequest("task-00000002", make_task(1).pdf).body()
    assert client.post(protocol.PATH, content=body).status_code == 401


def test_stranger_is_refused(client, keys):
    _, stranger, miner = keys
    body = protocol.RemediateRequest("task-00000003", make_task(1).pdf).body()
    assert _post(client, stranger, miner.hotkey.ss58_address, body).status_code == 403


def test_request_for_another_miner_is_refused(client, keys):
    val, stranger, _ = keys
    body = protocol.RemediateRequest("task-00000004", make_task(1).pdf).body()
    assert _post(client, val, stranger.hotkey.ss58_address, body).status_code == 401


def test_replayed_request_is_refused(client, keys):
    val, _, miner = keys
    body = protocol.RemediateRequest("task-00000005", make_task(1, max_pages=1).pdf).body()
    h = bt.http_auth.sign(val, method="POST", path=protocol.PATH, body=body, receiver_ss58=miner.hotkey.ss58_address)
    h["content-type"] = "application/json"
    assert client.post(protocol.PATH, content=body, headers=h).status_code == 200
    assert client.post(protocol.PATH, content=body, headers=h).status_code == 401


def test_oversized_body_is_refused(client, keys):
    val, _, miner = keys
    body = b"{" + b" " * (limits.MAX_REQUEST_BYTES + 10) + b"}"
    assert _post(client, val, miner.hotkey.ss58_address, body).status_code == 413


@pytest.mark.parametrize("bad", [
    {"spec": 99, "task_id": "abcdefgh", "pdf_b64": "", "lang": "en-US", "deadline_ms": 5000},
    {"spec": 1, "task_id": "../etc", "pdf_b64": "JVBERi0=", "lang": "en-US", "deadline_ms": 5000},
    {"spec": 1, "task_id": "abcdefgh", "pdf_b64": "not base64!", "lang": "en-US", "deadline_ms": 5000},
    {"spec": 1, "task_id": "abcdefgh", "pdf_b64": "aGVsbG8=", "lang": "en-US", "deadline_ms": 5000},
    {"spec": 1, "task_id": "abcdefgh", "pdf_b64": "JVBERi0=", "lang": "x" * 50, "deadline_ms": 5000},
    {"spec": 1, "task_id": "abcdefgh", "pdf_b64": "JVBERi0=", "lang": "en-US", "deadline_ms": True},
    [1, 2, 3],
])
def test_protocol_rejects_bad_requests(bad):
    with pytest.raises(protocol.ProtocolError):
        protocol.RemediateRequest.parse(json.dumps(bad).encode())


def test_response_for_another_task_is_rejected():
    body = protocol.RemediateResponse("task-aaaaaaaa", b"%PDF-1.7 x").body()
    with pytest.raises(protocol.ProtocolError):
        protocol.RemediateResponse.parse(body, "task-bbbbbbbb")


def test_weights_pay_only_for_lift_over_baseline():
    b = Book()
    for i in range(MIN_TASKS + 5):
        b.update(1, "hk1", 0.70, 0.70, 0.1, i)  # copies the baseline
        b.update(2, "hk2", 0.80, 0.70, 0.1, i)
        b.update(3, "hk3", 0.97, 0.70, 0.1, i)
    w = b.weights(owner_uid=0, live_uids={1, 2, 3})
    assert 1 not in w and w[3] > w[2] > 0
    assert sum(w.values()) == pytest.approx(1.0)


def test_weights_burn_when_nobody_beats_baseline():
    b = Book()
    for i in range(MIN_TASKS + 1):
        b.update(1, "hk1", 0.5, 0.7, 0.1, i)
    assert b.weights(owner_uid=0, live_uids={1}) == {0: 1.0}


def test_new_hotkey_on_a_uid_starts_from_zero():
    b = Book()
    for i in range(10):
        b.update(4, "old", 1.0, 0.5, 0.1, i)
    st = b.get(4, "new")
    assert st.ema == 0.0 and st.tasks == 0


def test_task_seeds_differ_per_miner_and_round():
    s = b"k" * 32
    seeds = {task_seed(s, r, u) for r in range(20) for u in range(20)}
    assert len(seeds) == 400


def test_ip_round_trip():
    assert protocol.ip_to_str(3232235777, 4) == "192.168.1.1"
    assert protocol.axon_url("2001:db8::1", 8901) == "http://[2001:db8::1]:8901"
    assert protocol.ip_to_str(1, 9) is None
