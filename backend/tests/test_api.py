from fastapi.testclient import TestClient
from api.main import app


def test_platform_and_experiment_api():
    with TestClient(app) as client:
        assert client.get("/").json()["version"] == "1.0.0"
        profile = client.post("/agents", json={"name": "Test Scout", "decision_mode": "rules", "personality": "balanced", "available_tools": ["rest", "eat"]})
        assert profile.status_code == 201
        assert client.get("/agents").status_code == 200
        assert profile.json()["available_tools"] == ["rest", "eat"]
        started = client.post("/simulation/start", json={
            "environment": "coordination_lab",
            "agents": [{"name": "Blackboard Agent", "decision_mode": "rules", "personality": "balanced"}]
        })
        assert started.status_code == 200
        assert started.json()["world"]["environment"] == "coordination_lab"
        message = client.post("/simulation/messages", json={"sender": "Blackboard Agent", "recipient": "all", "content": "ready"})
        assert message.status_code == 200
        assert client.get("/ollama/status").status_code == 200
        response = client.post("/experiments", json={
            "name": "API smoke test", "environment": "survival_island", "tick_limit": 4,
            "trials": 2, "seed": 100,
            "agents": [
                {"name": "A", "decision_mode": "rules", "personality": "balanced"},
                {"name": "B", "decision_mode": "rules", "personality": "cautious"}
            ]
        })
        assert response.status_code == 201, response.text
        result = response.json()
        assert result["status"] == "completed"
        assert len(result["trials"]) == 2
        assert result["summary"]["survival_rate"] >= 0
        assert client.get(f"/experiments/{result['id']}").status_code == 200
        second = client.post("/experiments", json={
            "name": "API comparison baseline", "environment": "coordination_lab", "tick_limit": 3,
            "trials": 1, "seed": 101,
            "agents": [{"name": "C", "decision_mode": "rules", "personality": "balanced"}]
        })
        assert second.status_code == 201, second.text
        comparison = client.post("/experiments/compare", json={"ids": [result["id"], second.json()["id"]]})
        assert comparison.status_code == 200
        assert len(comparison.json()["metrics"]) >= 5
        assert "summary_stddev" in result
        assert "goal_completion_rate" in result["summary"]
