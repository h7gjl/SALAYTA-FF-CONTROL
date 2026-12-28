import os
import sys
import tempfile
import unittest

DB_DIR = tempfile.mkdtemp(prefix="salayta-sim-test-")
os.environ["SALAYTA_SIM_DB"] = os.path.join(DB_DIR, "test.db")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "simulator"))
import app as simulator


class SimulatorApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        simulator.init_db()

    def setUp(self):
        self.client = simulator.app.test_client()
        self.client.post("/api/demo/reset", base_url="http://localhost")

    def test_health(self):
        response = self.client.get("/api/health", base_url="http://localhost")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["ok"])

    def test_player_room_membership_and_clan(self):
        player = self.client.post(
            "/api/players", json={"nickname": "TestPlayer", "level": 12},
            base_url="http://localhost"
        )
        self.assertEqual(player.status_code, 201)
        player_id = player.get_json()["id"]

        room = self.client.post(
            "/api/rooms", json={"name": "TestRoom", "capacity": 4},
            base_url="http://localhost"
        )
        self.assertEqual(room.status_code, 201)
        room_id = room.get_json()["id"]

        joined = self.client.post(
            f"/api/rooms/{room_id}/join", json={"player_id": player_id},
            base_url="http://localhost"
        )
        self.assertEqual(joined.status_code, 200)

        state = self.client.get("/api/state", base_url="http://localhost").get_json()
        self.assertEqual(state["counts"]["players"], 1)
        self.assertEqual(state["rooms"][0]["members"][0]["id"], player_id)

        clan = self.client.post(
            "/api/clans", json={"name": "TestClan", "tag": "TST"},
            base_url="http://localhost"
        )
        self.assertEqual(clan.status_code, 201)
        self.assertEqual(clan.get_json()["tag"], "TST")

    def test_remote_api_requires_token_and_allowed_origin(self):
        simulator.ADMIN_TOKEN = "test-secret"
        simulator.ALLOWED_ORIGINS = {"https://h7gjl.github.io"}
        denied = self.client.get(
            "/api/state", base_url="https://service.example",
            environ_overrides={"REMOTE_ADDR": "203.0.113.10"},
            headers={"Origin": "https://h7gjl.github.io"}
        )
        self.assertEqual(denied.status_code, 401)
        allowed = self.client.get(
            "/api/state", base_url="https://service.example",
            environ_overrides={"REMOTE_ADDR": "203.0.113.10"},
            headers={"Origin": "https://h7gjl.github.io", "X-SALAYTA-TOKEN": "test-secret"}
        )
        self.assertEqual(allowed.status_code, 200)
        simulator.ADMIN_TOKEN = ""
        simulator.ALLOWED_ORIGINS = set()


if __name__ == "__main__":
    unittest.main()
