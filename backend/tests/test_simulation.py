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
