import pytest
from fastapi.testclient import TestClient
import sys, pathlib

# Ensure app is importable
sys.path.append(str(pathlib.Path(__file__).resolve().parents[1]))
from syntar import app

client = TestClient(app)

def test_health_check():
    resp = client.get("/api/forks")
    assert resp.status_code in (200, 401)  # 401 if no token, 200 if dev
    assert isinstance(resp.json(), (list, dict))

def test_spawn_and_list():
    # Try spawning a fork (dev mode must be enabled for success)
    resp = client.post("/api/spawn", json={"name": "pytest-fork", "traits": ["testy", "brave"]})
    assert resp.status_code in (200, 400)  # 400 if strict validation rejects

    # List forks (should always succeed)
    resp = client.get("/api/forks")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)

def test_logs():
    resp = client.get("/api/logs/trace?limit=5")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
