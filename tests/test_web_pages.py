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
    assert "India's DPDP Rules, 2025" in response.text
    assert "250 Crore" in response.text
    assert "The missing privacy layer" in response.text
    assert "Meet DPDP Shield" in response.text
    assert "View Official PIB Release" in response.text
    assert "pib-backgrounder-2025.pdf" in response.text
    assert "Explore Official Legal Documents" in response.text
    assert "13 May 2027" in response.text
    assert "Groq" in response.text
    assert "not legal advice" in response.text


def test_static_css_js_and_evidence_pdfs_available():
    assert client.get("/static/style.css").status_code == 200
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/evaluation.js").status_code == 200
    assert client.get("/static/evaluation-results.json").status_code == 200
    assert client.get("/static/evidence/pib-backgrounder-2025.pdf").status_code == 200
    assert client.get("/static/evidence/dpdp-act-2023.pdf").status_code == 200
    assert client.get("/static/evidence/dpdp-rules-2025.pdf").status_code == 200
    assert client.get("/static/evidence/commencement-notification-gsr-843e.pdf").status_code == 200


def test_evaluation_page_loads_with_overall_metrics_and_limitations():
    response = client.get("/evaluation")
    assert response.status_code == 200
    assert "Detection Evaluation" in response.text
    assert 'id="overallPrecision"' in response.text
    assert 'id="overallRecall"' in response.text
    assert 'id="overallF1"' in response.text
    assert "What the benchmark exposed" in response.text
    assert "Methodology" in response.text
    assert "Limitation" in response.text


def test_existing_health_and_scan_api_still_work():
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "project": "DPDP Shield"}

    scan = client.post("/v1/scan", json={"text": "My PAN is QWERT1234Z."})
    assert scan.status_code == 200
    assert scan.json()["masked_text"] == "My PAN is [PAN_1]."
