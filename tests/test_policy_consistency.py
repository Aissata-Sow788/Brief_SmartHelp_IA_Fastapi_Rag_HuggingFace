import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import routes
from app.main import app


class PolicyConsistencyTests(unittest.TestCase):
    def test_visible_damage_uses_damage_policy_and_requires_time_check(self):
        image_result = {
            "diagnostic": "Produit cassé ou endommagé visible (fissures, éclats)",
            "defaut_detecte": True,
            "confidence": 0.95,
        }

        with (
            patch.object(routes, "build_index", return_value=object()),
            patch.object(
                routes,
                "transcribe_audio",
                return_value="Bonjour, l'avenir est cassé.",
            ),
            patch.object(routes, "classify_image", return_value=image_result),
            patch.object(
                routes,
                "search",
                return_value='- Règle 3.3 (Colis perdu) : Statut associé : "Remboursable".',
            ),
        ):
            response = TestClient(app).post(
                "/support-ticket",
                files={
                    "audio": ("voice.wav", b"audio", "audio/wav"),
                    "image": ("product.png", b"image", "image/png"),
                },
            )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["matched_policy"].startswith("- Règle 1.1"))
        self.assertEqual(body["proposed_status"], "À vérifier")


if __name__ == "__main__":
    unittest.main()
