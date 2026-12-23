from fastapi.testclient import TestClient


VALID_COFFEE = {"drink_type": "Espresso", "size_ml": 60}


def test_create_coffee(client: TestClient):
    r = client.post("/api/coffee/", json=VALID_COFFEE)
    assert r.status_code == 201
    data = r.json()
    assert data["drink_type"] == "Espresso"
    assert data["size_ml"] == 60
    assert data["id"] is not None


def test_list_coffees_empty(client: TestClient):
    r = client.get("/api/coffee/")
    assert r.status_code == 200
    assert r.json() == []


def test_list_coffees_newest_first(client: TestClient):
    client.post(
        "/api/coffee/", json={**VALID_COFFEE, "logged_at": "2024-01-01T10:00:00Z"}
    )
    client.post(
        "/api/coffee/", json={**VALID_COFFEE, "logged_at": "2024-01-02T10:00:00Z"}
    )
    data = client.get("/api/coffee/").json()
    assert data[0]["logged_at"] > data[1]["logged_at"]


def test_get_coffee(client: TestClient):
    cid = client.post("/api/coffee/", json=VALID_COFFEE).json()["id"]
    r = client.get(f"/api/coffee/{cid}")
    assert r.status_code == 200
    assert r.json()["id"] == cid


def test_get_coffee_not_found(client: TestClient):
    assert client.get("/api/coffee/999").status_code == 404


def test_delete_coffee(client: TestClient):
    cid = client.post("/api/coffee/", json=VALID_COFFEE).json()["id"]
    assert client.delete(f"/api/coffee/{cid}").status_code == 200
    assert client.get(f"/api/coffee/{cid}").status_code == 404


def test_delete_coffee_not_found(client: TestClient):
    assert client.delete("/api/coffee/999").status_code == 404


def test_patch_coffee(client: TestClient):
    cid = client.post("/api/coffee/", json=VALID_COFFEE).json()["id"]
    r = client.patch(f"/api/coffee/{cid}", json={"notes": "good"})
    assert r.status_code == 200
    assert r.json()["notes"] == "good"


def test_patch_coffee_not_found(client: TestClient):
    assert client.patch("/api/coffee/999", json={"notes": "x"}).status_code == 404


# --- Validation: create ---


def test_create_empty_drink_type(client: TestClient):
    r = client.post("/api/coffee/", json={"drink_type": "", "size_ml": 60})
    assert r.status_code == 422


def test_create_whitespace_drink_type(client: TestClient):
    r = client.post("/api/coffee/", json={"drink_type": "   ", "size_ml": 60})
    assert r.status_code == 422


def test_create_negative_size_ml(client: TestClient):
    r = client.post("/api/coffee/", json={"drink_type": "Latte", "size_ml": -5})
    assert r.status_code == 422


def test_create_negative_caffeine_mg(client: TestClient):
    r = client.post(
        "/api/coffee/", json={"drink_type": "Latte", "size_ml": 60, "caffeine_mg": -1}
    )
    assert r.status_code == 422


# --- Validation: PATCH invalid values ---


def test_patch_size_ml_negative(client: TestClient):
    cid = client.post("/api/coffee/", json=VALID_COFFEE).json()["id"]
    r = client.patch(f"/api/coffee/{cid}", json={"size_ml": -5})
    assert r.status_code == 422
    # List should still work
    assert client.get("/api/coffee/").status_code == 200


def test_patch_empty_drink_type(client: TestClient):
    cid = client.post("/api/coffee/", json=VALID_COFFEE).json()["id"]
    r = client.patch(f"/api/coffee/{cid}", json={"drink_type": ""})
    assert r.status_code == 422


def test_patch_caffeine_mg_negative(client: TestClient):
    cid = client.post("/api/coffee/", json=VALID_COFFEE).json()["id"]
    r = client.patch(f"/api/coffee/{cid}", json={"caffeine_mg": -1})
    assert r.status_code == 422


# --- PATCH null handling ---


def test_patch_drink_type_null(client: TestClient):
    cid = client.post("/api/coffee/", json=VALID_COFFEE).json()["id"]
    r = client.patch(f"/api/coffee/{cid}", json={"drink_type": None})
    assert r.status_code == 422


def test_patch_size_ml_null(client: TestClient):
    cid = client.post("/api/coffee/", json=VALID_COFFEE).json()["id"]
    r = client.patch(f"/api/coffee/{cid}", json={"size_ml": None})
    assert r.status_code == 422


def test_patch_logged_at_null(client: TestClient):
    cid = client.post("/api/coffee/", json=VALID_COFFEE).json()["id"]
    r = client.patch(f"/api/coffee/{cid}", json={"logged_at": None})
    assert r.status_code == 422


# --- Timezone normalization ---


def test_patch_logged_at_timezone_normalized(client: TestClient):
    cid = client.post("/api/coffee/", json=VALID_COFFEE).json()["id"]
    r = client.patch(
        f"/api/coffee/{cid}", json={"logged_at": "2024-06-15T12:00:00+05:00"}
    )
    assert r.status_code == 200
    # +05:00 offset means stored as 07:00 UTC
    assert "07:00:00" in r.json()["logged_at"]


def test_create_logged_at_timezone_normalized(client: TestClient):
    r = client.post(
        "/api/coffee/", json={**VALID_COFFEE, "logged_at": "2024-06-15T12:00:00+05:00"}
    )
    assert r.status_code == 201
    assert "07:00:00" in r.json()["logged_at"]
