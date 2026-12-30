# SPDX-License-Identifier: LicenseRef-zkasuran-SAND-1.0
"""The product API: real remediation of a sample, and refusals for hostile uploads and ids."""

import time

import pytest
from fastapi.testclient import TestClient

from gateway import app as gw
from readpath import limits, sandbox


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(gw, "STATE", tmp_path)
    gw._hits.clear()
    return TestClient(gw.app)


def test_sample_runs_through_reference_miners_and_scores(client):
    r = client.post("/api/samples/budget-red-mesa/remediate")
    assert r.status_code == 200
    d = r.json()
    assert d["status"] == "done" and d["source"] == "reference"
    assert d["score"]["score"] > d["baseline"]
    assert d["after"]["tagged"] and not d["before"]["tagged"]
    assert all(d["after"]["checks"].values())
    page = client.get(d["page_urls"][0])
    assert page.status_code == 200 and page.content[:4] == b"\x89PNG"
    pdf = client.get(d["tagged_url"])
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF-")


def test_upload_of_a_non_pdf_is_refused(client):
    r = client.post("/api/remediate", content=b"hello", headers={"content-type": "application/pdf"})
    assert r.status_code == 422


def test_oversized_upload_is_refused(client):
    big = b"%PDF-1.7\n" + b"0" * (limits.MAX_PDF_BYTES + 1)
    r = client.post("/api/remediate", content=big, headers={"content-type": "application/pdf"})
    assert r.status_code == 413


@pytest.mark.parametrize("path", ["/api/tasks/..%2F..%2Fetc", "/api/tasks/ABC", "/api/jobs/x/pages/0.png",
                                  "/api/jobs/aaaaaaaaaaaaaaaaaaaa/tagged.pdf", "/api/samples/nope"])
def test_bad_ids_are_refused(client, path):
    assert client.get(path).status_code in (400, 404)


def test_remediation_is_rate_limited(client):
    codes = [client.post("/api/remediate", content=b"x").status_code for _ in range(14)]
    assert 429 in codes


def test_subnet_without_validator_state_is_not_live(client):
    d = client.get("/api/subnet").json()
    assert d["live"] is False and d["miners"] == []


def _sleep():
    time.sleep(5)


def _hog():
    return bytearray(4 * 1024 * 1024 * 1024)


def test_sandbox_deadline():
    with pytest.raises(TimeoutError):
        sandbox.run(_sleep, timeout=0.5)


def test_sandbox_memory_cap():
    with pytest.raises(RuntimeError):
        sandbox.run(_hog, timeout=10, mem=512 * 1024 * 1024)
