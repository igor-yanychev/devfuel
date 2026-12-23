from fastapi.testclient import TestClient


VALID_GYM = {"activity_type": "Running", "duration_minutes": 30}


def test_create_gym_session(client: TestClient):
    r = client.post("/api/gym/", json=VALID_GYM)
    assert r.status_code == 201
    data = r.json()
    assert data["activity_type"] == "Running"
    assert data["duration_minutes"] == 30
    assert data["id"] is not None


def test_list_gym_sessions_empty(client: TestClient):
    r = client.get("/api/gym/")
    assert r.status_code == 200
    assert r.json() == []


def test_list_gym_sessions_newest_first(client: TestClient):
    client.post("/api/gym/", json={**VALID_GYM, "logged_at": "2024-01-01T10:00:00Z"})
    client.post("/api/gym/", json={**VALID_GYM, "logged_at": "2024-01-02T10:00:00Z"})
    data = client.get("/api/gym/").json()
    assert data[0]["logged_at"] > data[1]["logged_at"]


def test_get_gym_session(client: TestClient):
    gid = client.post("/api/gym/", json=VALID_GYM).json()["id"]
    r = client.get(f"/api/gym/{gid}")
    assert r.status_code == 200
    assert r.json()["id"] == gid


def test_get_gym_session_not_found(client: TestClient):
    assert client.get("/api/gym/999").status_code == 404


def test_delete_gym_session(client: TestClient):
    gid = client.post("/api/gym/", json=VALID_GYM).json()["id"]
    assert client.delete(f"/api/gym/{gid}").status_code == 200
    assert client.get(f"/api/gym/{gid}").status_code == 404


def test_delete_gym_session_not_found(client: TestClient):
    assert client.delete("/api/gym/999").status_code == 404


def test_patch_gym_session(client: TestClient):
    gid = client.post("/api/gym/", json=VALID_GYM).json()["id"]
    r = client.patch(f"/api/gym/{gid}", json={"notes": "felt great"})
    assert r.status_code == 200
    assert r.json()["notes"] == "felt great"


def test_patch_gym_session_not_found(client: TestClient):
    assert client.patch("/api/gym/999", json={"notes": "x"}).status_code == 404


# --- Validation: create ---


def test_create_empty_activity_type(client: TestClient):
    r = client.post("/api/gym/", json={"activity_type": "", "duration_minutes": 30})
    assert r.status_code == 422


def test_create_whitespace_activity_type(client: TestClient):
    r = client.post("/api/gym/", json={"activity_type": "   ", "duration_minutes": 30})
    assert r.status_code == 422


def test_create_negative_duration(client: TestClient):
    r = client.post(
        "/api/gym/", json={"activity_type": "Running", "duration_minutes": -5}
    )
    assert r.status_code == 422


def test_create_zero_duration(client: TestClient):
    r = client.post(
        "/api/gym/", json={"activity_type": "Running", "duration_minutes": 0}
    )
    assert r.status_code == 422


def test_create_invalid_intensity(client: TestClient):
    r = client.post("/api/gym/", json={**VALID_GYM, "intensity": "extreme"})
    assert r.status_code == 422


def test_create_valid_intensity(client: TestClient):
    r = client.post("/api/gym/", json={**VALID_GYM, "intensity": "high"})
    assert r.status_code == 201
    assert r.json()["intensity"] == "high"


# --- Validation: PATCH invalid values ---


def test_patch_duration_minutes_zero(client: TestClient):
    gid = client.post("/api/gym/", json=VALID_GYM).json()["id"]
    r = client.patch(f"/api/gym/{gid}", json={"duration_minutes": 0})
    assert r.status_code == 422
    # List should still work
    assert client.get("/api/gym/").status_code == 200


def test_patch_empty_activity_type(client: TestClient):
    gid = client.post("/api/gym/", json=VALID_GYM).json()["id"]
    r = client.patch(f"/api/gym/{gid}", json={"activity_type": ""})
    assert r.status_code == 422


# --- PATCH null handling ---


def test_patch_activity_type_null(client: TestClient):
    gid = client.post("/api/gym/", json=VALID_GYM).json()["id"]
    r = client.patch(f"/api/gym/{gid}", json={"activity_type": None})
    assert r.status_code == 422


def test_patch_duration_minutes_null(client: TestClient):
    gid = client.post("/api/gym/", json=VALID_GYM).json()["id"]
    r = client.patch(f"/api/gym/{gid}", json={"duration_minutes": None})
    assert r.status_code == 422


def test_patch_logged_at_null(client: TestClient):
    gid = client.post("/api/gym/", json=VALID_GYM).json()["id"]
    r = client.patch(f"/api/gym/{gid}", json={"logged_at": None})
    assert r.status_code == 422


# --- Timezone normalization ---


def test_patch_logged_at_timezone_normalized(client: TestClient):
    gid = client.post("/api/gym/", json=VALID_GYM).json()["id"]
    r = client.patch(f"/api/gym/{gid}", json={"logged_at": "2024-06-15T12:00:00+05:00"})
    assert r.status_code == 200
    assert "07:00:00" in r.json()["logged_at"]


def test_create_logged_at_timezone_normalized(client: TestClient):
    r = client.post(
        "/api/gym/", json={**VALID_GYM, "logged_at": "2024-06-15T12:00:00+05:00"}
    )
    assert r.status_code == 201
    assert "07:00:00" in r.json()["logged_at"]
