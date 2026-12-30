import pytest
from fastapi.testclient import TestClient
from backend.app.core.config import settings

@pytest.fixture
def auth_token(client: TestClient):
    # Register and login to get token
    client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": "sim@example.com", "password": "testpassword", "full_name": "Sim User"},
    )
    response = client.post(
        f"{settings.API_V1_STR}/auth/login/access-token",
        data={"username": "sim@example.com", "password": "testpassword"},
    )
    return response.json()["access_token"]

def test_simulation_flow(client: TestClient, auth_token: str):
    headers = {"Authorization": f"Bearer {auth_token}"}
    
    # Get initial state
    response = client.get(f"{settings.API_V1_STR}/simulation/state", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert "revenue" in data
    assert data["quarter"] == 0
    
    # Take a step
    response = client.post(
        f"{settings.API_V1_STR}/simulation/step",
        headers=headers,
        json={"action": "increase_marketing", "amount": 5000}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["quarter"] == 1
    
    # Check history
    response = client.get(f"{settings.API_V1_STR}/simulation/history", headers=headers)
    assert response.status_code == 200
    assert len(response.json()["history"]) == 1


def test_guest_simulation_flow(client: TestClient):
    # Start guest session without auth
    res = client.get(f"{settings.API_V1_STR}/simulation/guest/state")
    assert res.status_code == 200
    data = res.json()
    guest_id = data["guest_id"]
    assert guest_id
    assert data["quarter"] == 0

    # Take a guest step
    step_res = client.post(
        f"{settings.API_V1_STR}/simulation/guest/step",
        json={"guest_id": guest_id, "action": "increase_marketing", "amount": 5000},
    )
    assert step_res.status_code == 200
    assert step_res.json()["quarter"] == 1

    # Guest history
    hist_res = client.get(
        f"{settings.API_V1_STR}/simulation/guest/history",
        params={"guest_id": guest_id},
    )
    assert hist_res.status_code == 200
    assert len(hist_res.json()["history"]) == 1


def test_agent_step_flow(client: TestClient):
    reset_res = client.post(
        f"{settings.API_V1_STR}/simulation/agent-reset",
        json={"task": "survive", "seed": 42, "difficulty": "medium"},
    )
    assert reset_res.status_code == 200
    session_id = reset_res.json()["session_id"]

    for expected_quarter in range(1, 5):
        step_res = client.post(
            f"{settings.API_V1_STR}/simulation/agent-step",
            json={"session_id": session_id, "task": "survive"},
        )
        assert step_res.status_code == 200
        payload = step_res.json()
        for key in ("observation", "action", "reason", "reward", "reward_breakdown", "new_state", "done"):
            assert key in payload
        rb = payload["reward_breakdown"]
        assert abs(max(rb["profit_points"] + rb["share_points"] + rb["csat_points"], 0.0) - payload["reward"]) <= 0.003
        assert payload["new_state"]["quarter"] == expected_quarter
        assert isinstance(payload["reason"], str) and len(payload["reason"]) > 10
    assert payload["done"] is True


def test_agent_compare_and_validation(client: TestClient):
    res = client.post(
        f"{settings.API_V1_STR}/simulation/agent-compare",
        json={"task": "grow_market_share", "seed": 42, "difficulty": "medium"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["winner"] in ("rule_agent", "random_agent", "tie")
    assert data["rule_agent"]["quarters"] == 8
    assert data["random_agent"]["quarters"] == 8

    bad_res = client.post(
        f"{settings.API_V1_STR}/simulation/agent-compare",
        json={"task": "invalid_task", "seed": 42, "difficulty": "medium"},
    )
    assert bad_res.status_code == 422


def test_health_endpoint(client: TestClient):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "healthy"}


def test_goldiq_guest_and_agent_rules(client: TestClient):
    from backend.app.services.agent_service import decide_goldiq_action

    # 1. Agent rule checks
    act_margin, _, r_margin = decide_goldiq_action({"goldiq_metrics": {"margin_pct": 22.0, "gold_rate_per_g": 72.0, "last_approved_gold_rate": 72.0}})
    assert act_margin == "raise_price" and "25%" in r_margin

    act_gold, _, r_gold = decide_goldiq_action({"goldiq_metrics": {"margin_pct": 35.0, "gold_rate_per_g": 76.5, "last_approved_gold_rate": 72.0}})
    assert act_gold == "raise_price" and "price review" in r_gold.lower()

    act_rev, _, _ = decide_goldiq_action({"goldiq_metrics": {"margin_pct": 35.0, "gold_rate_per_g": 72.0, "last_approved_gold_rate": 72.0, "reviews_rating": 4.4, "return_pct": 3.0}})
    assert act_rev == "quality_fix"

    act_conv, _, _ = decide_goldiq_action({"goldiq_metrics": {"margin_pct": 35.0, "gold_rate_per_g": 72.0, "last_approved_gold_rate": 72.0, "reviews_rating": 4.8, "return_pct": 2.0, "conversion_pct": 1.4}})
    assert act_conv == "improve_photos_video"

    # 2. Guest flow on goldiq_ceo
    reset_res = client.post(f"{settings.API_V1_STR}/simulation/guest/reset", json={"task": "goldiq_ceo", "seed": 42, "difficulty": "medium"})
    assert reset_res.status_code == 200
    gdata = reset_res.json()
    assert gdata["goldiq_metrics"]["label"] == "Planning simulator - sample data"
    gid = gdata["guest_id"]

    for act in ("improve_photos_video", "etsy_ads", "push_14k"):
        sres = client.post(f"{settings.API_V1_STR}/simulation/guest/step", json={"guest_id": gid, "action": act, "amount": 500})
        assert sres.status_code == 200
    assert sres.json()["quarter"] == 3

    # 3. Watch Agent + Compare on goldiq_ceo
    astep = client.post(f"{settings.API_V1_STR}/simulation/agent-step", json={"task": "goldiq_ceo", "seed": 42})
    assert astep.status_code == 200
    rb = astep.json()["reward_breakdown"]
    assert rb["orders_points"] is not None and rb["rating_points"] is not None

    acomp = client.post(f"{settings.API_V1_STR}/simulation/agent-compare", json={"task": "goldiq_ceo", "seed": 42})
    assert acomp.status_code == 200
    assert acomp.json()["winner"] in ("rule_agent", "random_agent", "tie")
