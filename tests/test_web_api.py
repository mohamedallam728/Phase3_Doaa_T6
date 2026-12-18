"""Tests of the web layer: JSON API (campus_parking.web.api) and the HTTP server."""
import json
import threading
import urllib.error
import urllib.request

import pytest

from campus_parking.web.api import Api
from campus_parking.web.server import make_server


class Client:
    """Calls Api.dispatch like the HTTP server does, remembering the session token."""

    def __init__(self, api):
        self.api, self.token = api, ""

    def call(self, method, path, body=None, query=None, expect=200):
        status, data = self.api.dispatch(method, path, query, body, self.token)
        assert status == expect, data
        return data

    def get(self, path, **kw):
        return self.call("GET", path, **kw)

    def post(self, path, body=None, **kw):
        return self.call("POST", path, body or {}, **kw)

    def login(self, email, password):
        self.token = self.post("/login", {"email": email, "password": password})["token"]
        return self


@pytest.fixture
def api(env):
    return Api(env.app)


def as_student(api):
    return Client(api).login("student@campus.edu", "student123")


def as_admin(api):
    return Client(api).login("admin@campus.edu", "admin1234")


def test_login_hides_secrets_and_rejects_bad_password(api):
    data = Client(api).post("/login", {"email": "student@campus.edu", "password": "student123"})
    assert data["user"]["role"] == "STUDENT" and "REGISTER_VEHICLE" in data["user"]["permissions"]
    assert "password_hash" not in data["user"] and "salt" not in data["user"]
    err = Client(api).post("/login", {"email": "student@campus.edu", "password": "nope"}, expect=401)
    assert err["kind"] == "AuthenticationError"


def test_requests_without_session_are_refused(api):
    assert Client(api).get("/vehicles", expect=401)["kind"] == "SessionExpired"
    student = as_student(api)
    student.post("/logout")
    student.get("/me", expect=401)


def test_lockout_is_reported_as_423(api):
    for _ in range(5):
        Client(api).post("/login", {"email": "staff@campus.edu", "password": "bad"}, expect=401)
    Client(api).post("/login", {"email": "staff@campus.edu", "password": "staff1234"}, expect=423)


def test_full_member_journey(api):
    student, admin = as_student(api), as_admin(api)
    vehicle = student.post("/vehicles", {"plate": "abc 1234", "make": "Toyota"})["vehicle"]
    assert vehicle["plate"] == "ABC 1234"
    student.post("/permits", {"vehicle_id": vehicle["id"], "zone_id": "zone-b"}, expect=409)
    permit = student.post("/permits", {"vehicle_id": vehicle["id"], "zone_id": "zone-a"})["permit"]
    assert permit["status"] == "PENDING" and permit["zone_name"].startswith("Zone A")

    pending = admin.get("/admin/permits/pending")["permits"]
    assert [p["plate"] for p in pending] == ["ABC 1234"]
    admin.post(f"/admin/permits/{permit['id']}/approve")
    assert student.get("/vehicles")["vehicles"][0]["permit_status"] == "ACTIVE"

    gate = Client(api)                                    # the gate simulator needs no login
    granted = gate.post("/gate/entry", {"plate": "ABC 1234", "gate_id": "G1"})
    assert granted["decision"] == "GRANTED" and granted["zone"]["available"] == 99
    assert gate.post("/gate/entry", {"plate": "ZZZ 999", "gate_id": "G1"})["reason"] == "unrecognized"
    gate.post("/gate/entry", {"plate": "ABC 1234", "gate_id": "G9"}, expect=404)

    officer = Client(api).login("security@campus.edu", "security123")
    officer.post("/officer/violations", {"plate": "ABC 1234", "type": "WRONG_ZONE"}, expect=400)
    logged = officer.post("/officer/violations",
                          {"plate": "ABC 1234", "type": "WRONG_ZONE", "photo_ref": "p.jpg"})
    assert logged["fine"]["amount"] == 100
    assert officer.get("/officer/violations")["violations"][0]["fine_amount"] == 100

    fines = student.get("/fines")
    assert fines["outstanding"] == 100 and fines["fines"][0]["can_appeal"] is True
    fine_id = fines["fines"][0]["id"]
    assert student.post(f"/fines/{fine_id}/pay")["payment"]["status"] == "CONFIRMED"
    assert student.get("/fines")["outstanding"] == 0
    student.post(f"/fines/{fine_id}/pay", expect=409)     # already paid
    assert any("Payment confirmed" in n["message"]
               for n in student.get("/notifications")["notifications"])


def test_appeal_flow(api, env):
    student, admin = as_student(api), as_admin(api)
    student.post("/vehicles", {"plate": "ABC 1234"})
    officer = Client(api).login("security@campus.edu", "security123")
    officer.post("/officer/violations",
                 {"plate": "ABC 1234", "type": "DISABLED_SPOT_MISUSE", "photo_ref": "p.jpg"})
    fine_id = student.get("/fines")["fines"][0]["id"]
    student.post(f"/fines/{fine_id}/appeal", {"reason": "I have a disabled badge"})
    fine = student.get("/fines")["fines"][0]
    assert fine["status"] == "UNDER_APPEAL" and fine["can_appeal"] is False
    appeal = admin.get("/admin/appeals/pending")["appeals"][0]
    assert appeal["fine_amount"] == 200 and appeal["member_name"] == env.student.name
    admin.post(f"/admin/appeals/{appeal['id']}/decide", {"accept": "yes"}, expect=400)
    admin.post(f"/admin/appeals/{appeal['id']}/decide", {"accept": True})
    assert student.get("/fines")["fines"][0]["status"] == "WAIVED"


def test_visitor_pass_and_qr_scan(api):
    student = as_student(api)
    student.post("/passes", {"visitor_name": "Guest", "contact": "g@mail.com", "hours": 30},
                 expect=400)
    student.post("/passes", {"visitor_name": "Guest", "contact": "g@mail.com", "hours": "3"},
                 expect=400)
    token = student.post("/passes", {"visitor_name": "Guest", "contact": "g@mail.com",
                                     "hours": 3})["pass"]["token"]
    gate = Client(api)
    assert gate.post("/gate/scan", {"token": token, "gate_id": "G3"})["decision"] == "GRANTED"
    again = gate.post("/gate/scan", {"token": token, "gate_id": "G3"})
    assert (again["decision"], again["reason"]) == ("DENIED", "pass already used")
    assert student.get("/passes")["passes"][0]["status"] == "USED"


def test_role_based_access_over_http_api(api):
    student = as_student(api)
    student.get("/admin/dashboard", expect=403)
    student.get("/admin/permits/pending", expect=403)
    student.post("/it/override", {"gate_id": "G1", "reason": "x"}, expect=403)
    student.post("/it/purge", expect=403)
    student.get("/officer/violations", expect=403)
    as_admin(api).get("/vehicles", expect=403)


def test_admin_dashboard_zones_and_report(api):
    admin = as_admin(api)
    dash = admin.get("/admin/dashboard")
    assert [z["capacity"] for z in dash["occupancy"]] == [100, 50, 20]
    assert dash["pending_permits"] == 0
    admin.post("/admin/zones/zone-a/capacity", {"capacity": "120"}, expect=400)
    assert admin.post("/admin/zones/zone-a/capacity", {"capacity": 120})["zone"]["capacity"] == 120
    admin.get("/admin/report", query={"start": "2026-12-01", "end": "2026-11-01"}, expect=400)
    admin.get("/admin/report", query={"start": "yesterday"}, expect=400)
    assert admin.get("/admin/report")["count"] == 0


def test_it_override_is_visible_to_admin(api):
    it = Client(api).login("it@campus.edu", "itadmin123")
    it.post("/it/override", {"gate_id": "G1", "reason": ""}, expect=400)
    it.post("/it/override", {"gate_id": "G1", "reason": "camera failure"})
    assert it.get("/it/overrides")["overrides"][0]["reason"] == "camera failure"
    overrides = as_admin(api).get("/admin/overrides")["overrides"]
    assert overrides[0]["gate_name"] == "Gate 1" and overrides[0]["performed_by_name"] == "Ibrahim IT"
    assert it.post("/it/purge")["removed"] == 0


def test_unknown_routes_and_bad_bodies(api):
    client = Client(api)
    client.get("/nope", expect=404)
    client.get("/login", expect=405)
    client.call("POST", "/login", body=["not", "an", "object"], expect=400)
    client.post("/login", {"email": 5, "password": "x"}, expect=400)


def test_http_server_serves_frontend_and_api(env):
    server = make_server(env.app, port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"

    def fetch(path, data=None, headers=None):
        req = urllib.request.Request(base + path, data=data, headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=5) as res:
                return res.status, res.read(), res.headers
        except urllib.error.HTTPError as err:
            return err.code, err.read(), err.headers

    try:
        status, html, headers = fetch("/")
        assert status == 200 and b"<title>" in html
        assert "default-src 'self'" in headers["Content-Security-Policy"]
        assert fetch("/app.js")[0] == 200 and fetch("/styles.css")[0] == 200
        assert fetch("/../server.py")[0] == 404 and fetch("/%2e%2e/api.py")[0] == 404

        status, body, _ = fetch("/api/meta")
        assert status == 200 and [g["id"] for g in json.loads(body)["gates"]] == ["G1", "G2", "G3"]
        assert fetch("/api/login", data=b"{not json")[0] == 400
        status, body, _ = fetch("/api/login", data=json.dumps(
            {"email": "admin@campus.edu", "password": "admin1234"}).encode())
        token = json.loads(body)["token"]
        status, body, _ = fetch("/api/admin/dashboard", headers={"Authorization": f"Bearer {token}"})
        assert status == 200 and len(json.loads(body)["occupancy"]) == 3
        assert fetch("/api/admin/dashboard")[0] == 401
    finally:
        server.shutdown()
        server.server_close()


def test_gate_returns_guidance_and_blocks_double_entry(api):
    student, admin = as_student(api), as_admin(api)
    vehicle = student.post("/vehicles", {"plate": "ABC 1234"})["vehicle"]
    permit = student.post("/permits", {"vehicle_id": vehicle["id"], "zone_id": "zone-a"})["permit"]
    admin.post(f"/admin/permits/{permit['id']}/approve")
    assert student.get(f"/vehicles/{vehicle['id']}/guidance")["guidance"] is None   # not parked yet
    gate = Client(api)
    entry = gate.post("/gate/entry", {"plate": "ABC 1234", "gate_id": "G1"})
    assert entry["guidance"]["label"] == "A-001" and len(entry["guidance"]["bays"]) == 20
    again = gate.post("/gate/entry", {"plate": "ABC 1234", "gate_id": "G1"})
    assert (again["decision"], again["reason"], again["guidance"]) == ("DENIED", "already inside", None)
    assert again["zone"]["available"] == 99
    listed = student.get("/vehicles")["vehicles"][0]
    assert (listed["parked_zone"], listed["parked_label"]) == ("Zone A (Students)", "A-001")
    assert student.get(f"/vehicles/{vehicle['id']}/guidance")["guidance"]["spot"] == 1
    Client(api).login("staff@campus.edu", "staff1234").get(
        f"/vehicles/{vehicle['id']}/guidance", expect=409)        # someone else's car
    assert gate.post("/gate/exit", {"plate": "ABC 1234", "gate_id": "G1"})["guidance"] is None


def test_member_can_remove_a_vehicle(api):
    student, admin = as_student(api), as_admin(api)
    first = student.post("/vehicles", {"plate": "AAA 111"})["vehicle"]
    student.post("/vehicles", {"plate": "BBB 222"})
    student.post("/vehicles", {"plate": "CCC 333"}, expect=409)            # limit of 2
    permit = student.post("/permits", {"vehicle_id": first["id"], "zone_id": "zone-a"})["permit"]
    Client(api).login("staff@campus.edu", "staff1234").post(f"/vehicles/{first['id']}/remove", expect=409)
    assert student.post(f"/vehicles/{first['id']}/remove")["removed"]["plate"] == "AAA 111"
    student.post(f"/vehicles/{first['id']}/remove", expect=404)            # already gone
    student.post("/vehicles", {"plate": "CCC 333"})                        # place freed
    assert sorted(v["plate"] for v in student.get("/vehicles")["vehicles"]) == ["BBB 222", "CCC 333"]
    history = student.get("/permits")["permits"]
    assert [(p["id"], p["status"], p["plate"]) for p in history] == [(permit["id"], "REVOKED", "AAA 111")]
    assert admin.get("/admin/permits/pending")["permits"] == []
