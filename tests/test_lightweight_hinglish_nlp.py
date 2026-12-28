from app.services.scan_service import process_scan


def test_hinglish_name_and_location_context():
    res = process_scan("Mera naam Rahul hai. Main Ahmedabad mein rehta hoon.")
    assert "PERSON" in res.detected_types
    assert "LOCATION" in res.detected_types
    assert "Rahul" not in res.masked_text
    assert "Ahmedabad" not in res.masked_text
    assert res.masked_text == "Mera naam [PERSON_1] hai. Main [LOCATION_1] mein rehta hoon."


def test_english_name_and_address_context():
    res = process_scan("My name is Rahul and my current address is in Surat.")
    assert res.detected_types == ["PERSON", "LOCATION"]
    assert res.masked_text == "My name is [PERSON_1] and my current address is in [LOCATION_1]."


def test_hinglish_address_label():
    res = process_scan("Mera address Ahmedabad hai, PAN QWERT1234Z hai.")
    assert "LOCATION" in res.detected_types
    assert "PAN" in res.detected_types
    assert "Ahmedabad" not in res.masked_text
    assert "QWERT1234Z" not in res.masked_text


def test_healthcare_patient_name_and_location():
    res = process_scan(
        "Patient Ramesh is in Ahmedabad. Patient ID: MRN123456, Phone: 9876543210",
        domain="healthcare",
    )
    assert "PERSON" in res.detected_types
    assert "LOCATION" in res.detected_types
    assert "PATIENT_ID" in res.detected_types
    assert "PHONE" in res.detected_types
    for secret in ("Ramesh", "Ahmedabad", "MRN123456", "9876543210"):
        assert secret not in res.masked_text


def test_hard_negatives_do_not_trigger_context_rules():
    for msg in (
        "My name is not updated in the portal.",
        "Mera naam kya hai?",
        "I live in a flat.",
        "Patient report is ready.",
        "Please check my account balance.",
    ):
        res = process_scan(msg, domain="healthcare")
        assert res.detection_count == 0, f"Unexpected detection on {msg!r}: {res.detections}"
        assert res.masked_text == msg


def test_devanagari_verbs_not_flagged_as_person():
    res = process_scan("मेरा आधार नंबर 1234 5678 9012 है।")
    assert res.detected_types == ["AADHAAR"]
    assert res.detection_count == 1
