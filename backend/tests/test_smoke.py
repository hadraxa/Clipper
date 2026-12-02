"""Lightweight smoke tests: the app imports and core read-only endpoints work.

These tests intentionally avoid the heavy pipeline dependencies (ffmpeg,
Ollama, faster-whisper, mediapipe) so they run in CI and on dev machines.
"""
from fastapi.testclient import TestClient

import main

client = TestClient(main.app)


def test_health() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "data_dir" in body


def test_list_projects_is_a_list() -> None:
    response = client.get("/api/projects")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_styles_shape() -> None:
    response = client.get("/api/styles")
    assert response.status_code == 200
    styles = response.json()
    assert "classic" in styles
    for style in styles.values():
        assert {"label", "primary", "highlight", "uppercase", "box"} <= set(style)


def test_music_is_a_list() -> None:
    response = client.get("/api/music")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_missing_project_404() -> None:
    response = client.get("/api/projects/does-not-exist")
    assert response.status_code == 404
    assert "detail" in response.json()


def test_missing_job_404() -> None:
    response = client.get("/api/jobs/does-not-exist")
    assert response.status_code == 404


def test_create_project_requires_input() -> None:
    response = client.post("/api/projects", data={"link": "", "name": ""})
    assert response.status_code == 400
    assert "detail" in response.json()