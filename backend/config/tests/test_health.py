from rest_framework.test import APIClient


def test_health_is_public_and_returns_ok():
    response = APIClient().get("/api/v1/health/")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_schema_is_not_public_outside_development():
    response = APIClient().get("/api/v1/schema/")

    assert response.status_code == 403
