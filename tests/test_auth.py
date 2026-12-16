qimport unittest
from fastapi.testclient import TestClient
from main import create_app
from service import Action, AuthService, Role, Forbidden


class AuthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.now = 0
        cls.auth = AuthService(lambda: cls.now)
        cls.client = TestClient(create_app(cls.auth))
        cls.password = "test-only-password"
        cls.headers = {}
        for role in Role:
            data = dict(email=f"{role}@example.com", password=cls.password)
            if role == Role.CANDIDATE:
                assert cls.client.post("/auth/register", json=data).status_code == 201
            else:
                cls.auth.provision(**data, role=role)
            token = cls.client.post("/auth/login", json=data).json()["access_token"]
            cls.headers[role] = {"Authorization": "Bearer " + token}

    def test_matrix(self):
        for path, allowed in [("/checks/apply", Role.CANDIDATE),
                              ("/checks/import-jobs", Role.RECRUITER),
                              ("/admin/users", Role.ADMIN)]:
            self.assertEqual(self.client.get(path).status_code, 401)
            for role, headers in self.headers.items():
                result = self.client.get(path, headers=headers)
                self.assertEqual(result.status_code, 200 if role == allowed else 403)
                self.assertNotIn("password", result.text)

    def test_signup(self):
        data = dict(email="CANDIDATE@example.com", password=self.password)
        self.assertEqual(self.client.post("/auth/register", json=data).status_code, 409)
        data.update(email="new@example.com", role="admin")
        self.assertEqual(self.client.post("/auth/register", json=data).status_code, 422)

    def test_ownership(self):
        token = self.headers[Role.RECRUITER]["Authorization"].split()[1]
        user = self.auth.authenticate(token)
        self.auth.authorize(token, Action.EDIT_JOB, owner_id=user.id)
        for owner in (None, "another"):
            with self.assertRaises(Forbidden):
                self.auth.authorize(token, Action.EDIT_JOB, owner_id=owner)

    def test_sessions(self):
        data = dict(email="candidate@example.com", password="incorrect-password")
        self.assertEqual(self.client.post("/auth/login", json=data).status_code, 401)
        data["password"] = self.password
        for mode in ("logout", "expiry"):
            token = self.client.post("/auth/login", json=data).json()["access_token"]
            headers = {"Authorization": "Bearer " + token}
            self.assertEqual(self.client.get("/auth/me", headers=headers).status_code, 200)
            if mode == "logout":
                self.assertEqual(self.client.post("/auth/logout", headers=headers).status_code, 204)
            else:
                type(self).now += 1800
            self.assertEqual(self.client.get("/auth/me", headers=headers).status_code, 401)
