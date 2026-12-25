from unittest import TestCase

from fastapi.testclient import TestClient

from observatory.main import create_app


class HealthTests(TestCase):
    def test_api_liveness(self) -> None:
        with TestClient(create_app()) as client:
            response = client.get("/api/v1/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "service": "observatory-api"})

    def test_openapi_exposes_health(self) -> None:
        with TestClient(create_app()) as client:
            response = client.get("/openapi.json")
        self.assertEqual(response.status_code, 200)
        self.assertIn("/api/v1/health", response.json()["paths"])
