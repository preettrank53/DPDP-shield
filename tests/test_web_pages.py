from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_scanner_page_loads():
    response = client.get("/")
    assert response.status_code == 200
    assert "DPDP Shield" in response.text
    assert 'id="domainSelect"' in response.text
    assert 'id="messageInput"' in response.text
    assert 'id="scanBtn"' in response.text
    assert 'id="clearBtn"' in response.text
    assert 'id="loadExampleBtn"' in response.text
    assert 'id="copyBtn"' in response.text


def test_evidence_page_loads_with_sources_and_disclaimer():
    response = client.get("/evidence")
    assert response.status_code == 200
    assert "Why DPDP Shield?" in response.text
    assert "Section 8" in response.text
    assert "Rule 6" in response.text
    assert "May 2027" in response.text
    assert "not a legal compliance certification" in response.text


def test_static_css_js_and_evidence_images_available():
    assert client.get("/static/style.css").status_code == 200
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/evaluation.js").status_code == 200
    assert client.get("/static/evaluation-results.json").status_code == 200
    assert client.get("/static/evidence/dpdp-act-section-8.png").status_code == 200
    assert client.get("/static/evidence/dpdp-rules-rule-6.png").status_code == 200
    assert client.get("/static/evidence/commencement-notification.png").status_code == 200


def test_evaluation_page_loads_with_table_and_limitations():
    response = client.get("/evaluation")
    assert response.status_code == 200
    assert "Detection Evaluation" in response.text
    assert 'id="metricsBody"' in response.text
    assert "Methodology and limitations" in response.text


def test_existing_health_and_scan_api_still_work():
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "project": "DPDP Shield"}

    scan = client.post("/v1/scan", json={"text": "My PAN is QWERT1234Z."})
    assert scan.status_code == 200
    assert scan.json()["masked_text"] == "My PAN is [PAN_1]."
