"""API tests for the KrishiScan profile REST API.

Run from the project root:   python -m unittest discover -s tests -v
"""
import os
import sys
import tempfile
import unittest

# Use a throw-away database so the tests never touch your real data.
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
os.environ["KRISHI_DB"] = _tmp.name
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import app as krishi  # noqa: E402

VALID = {"full_name": "Rahim Uddin", "phone": "01712345678", "district": "Gazipur", "crops": "Rice"}


class ProfileApiTests(unittest.TestCase):
    def setUp(self):
        with krishi.sqlite3.connect(krishi.DB_PATH) as conn:
            conn.execute("DELETE FROM profiles")
        self.c = krishi.app.test_client()

    def create(self, **over):
        return self.c.post("/api/profiles", json={**VALID, **over})

    # ---- Create ----
    def test_create_returns_201_and_location(self):
        r = self.create()
        self.assertEqual(r.status_code, 201)
        self.assertIn("/api/profiles/", r.headers["Location"])
        body = r.get_json()
        self.assertEqual(body["full_name"], "Rahim Uddin")
        self.assertEqual(body["language"], "bn")  # default

    def test_create_rejects_bad_phone_with_422(self):
        r = self.create(phone="12345")
        self.assertEqual(r.status_code, 422)
        self.assertIn("phone", r.get_json()["details"])

    def test_create_requires_name_and_district(self):
        r = self.c.post("/api/profiles", json={"phone": "01712345678"})
        self.assertEqual(r.status_code, 422)
        self.assertEqual(set(r.get_json()["details"]), {"full_name", "district"})

    def test_duplicate_phone_returns_409(self):
        self.create()
        self.assertEqual(self.create(full_name="Someone Else").status_code, 409)

    def test_non_json_body_returns_400(self):
        r = self.c.post("/api/profiles", data="not json", content_type="text/plain")
        self.assertEqual(r.status_code, 400)

    # ---- Read ----
    def test_list_and_search(self):
        self.create()
        self.create(full_name="Karim Ali", phone="01811111111", district="Bogura", crops="Potato")
        self.assertEqual(len(self.c.get("/api/profiles").get_json()), 2)
        found = self.c.get("/api/profiles?q=bogura").get_json()
        self.assertEqual([p["full_name"] for p in found], ["Karim Ali"])

    def test_get_one_and_404(self):
        pid = self.create().get_json()["id"]
        self.assertEqual(self.c.get(f"/api/profiles/{pid}").status_code, 200)
        self.assertEqual(self.c.get("/api/profiles/9999").status_code, 404)

    # ---- Update ----
    def test_update_changes_only_sent_fields(self):
        pid = self.create().get_json()["id"]
        r = self.c.put(f"/api/profiles/{pid}", json={"district": "Mymensingh"})
        self.assertEqual(r.status_code, 200)
        body = r.get_json()
        self.assertEqual(body["district"], "Mymensingh")
        self.assertEqual(body["full_name"], "Rahim Uddin")

    def test_update_validates_and_404s(self):
        pid = self.create().get_json()["id"]
        self.assertEqual(self.c.put(f"/api/profiles/{pid}", json={"email": "bad"}).status_code, 422)
        self.assertEqual(self.c.put("/api/profiles/9999", json={"district": "X"}).status_code, 404)

    def test_update_to_taken_phone_returns_409(self):
        self.create()
        pid = self.create(full_name="Other", phone="01811111111").get_json()["id"]
        r = self.c.put(f"/api/profiles/{pid}", json={"phone": "01712345678"})
        self.assertEqual(r.status_code, 409)

    # ---- Delete ----
    def test_delete_204_then_404(self):
        pid = self.create().get_json()["id"]
        self.assertEqual(self.c.delete(f"/api/profiles/{pid}").status_code, 204)
        self.assertEqual(self.c.delete(f"/api/profiles/{pid}").status_code, 404)
        self.assertEqual(self.c.get(f"/api/profiles/{pid}").status_code, 404)

    # ---- Other ----
    def test_health_and_front_end(self):
        self.assertEqual(self.c.get("/api/health").get_json()["status"], "ok")
        page = self.c.get("/")
        self.assertEqual(page.status_code, 200)
        page.close()

    def test_wrong_method_is_json_405(self):
        r = self.c.patch("/api/profiles")
        self.assertEqual(r.status_code, 405)
        self.assertIn("error", r.get_json())


if __name__ == "__main__":
    unittest.main()
