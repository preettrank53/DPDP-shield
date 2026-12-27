import pytest

from app.safety.output_validator import MaskValidationError, validate_masked_output


def test_valid_pan_passes():
    validate_masked_output(
        "My PAN is QWERT1234Z.",
        [{"entity_type": "PAN", "start": 10, "end": 20}],
        "My PAN is [PAN_1].",
    )


def test_valid_aadhaar_passes():
    validate_masked_output(
        "My Aadhaar is 1234 5678 9012.",
        [{"entity_type": "AADHAAR", "start": 14, "end": 28}],
        "My Aadhaar is [AADHAAR_1].",
    )


def test_valid_phone_passes():
    validate_masked_output(
        "Call 9876543210.",
        [{"entity_type": "PHONE", "start": 5, "end": 15}],
        "Call [PHONE_1].",
    )


def test_valid_upi_passes():
    validate_masked_output(
        "UPI is preet@okaxis.",
        [{"entity_type": "UPI", "start": 7, "end": 19}],
        "UPI is [UPI_1].",
    )


def test_valid_bank_account_passes():
    validate_masked_output(
        "Account no 123456789012.",
        [{"entity_type": "BANK_ACCOUNT", "start": 11, "end": 23}],
        "Account no [BANK_ACCOUNT_1].",
    )


def test_multiple_detected_values_pass():
    validate_masked_output(
        "PAN QWERT1234Z, second PAN ABCDE1234F, phone 9876543210.",
        [
            {"entity_type": "PAN", "start": 4, "end": 14},
            {"entity_type": "PAN", "start": 27, "end": 37},
            {"entity_type": "PHONE", "start": 45, "end": 55},
        ],
        "PAN [PAN_1], second PAN [PAN_2], phone [PHONE_1].",
    )


def test_detected_value_still_present_fails():
    with pytest.raises(MaskValidationError):
        validate_masked_output(
            "My PAN is QWERT1234Z.",
            [{"entity_type": "PAN", "start": 10, "end": 20}],
            "My PAN is [PAN_1] (QWERT1234Z).",
        )


def test_unchanged_text_with_detections_fails():
    with pytest.raises(MaskValidationError):
        validate_masked_output(
            "My PAN is QWERT1234Z.",
            [{"entity_type": "PAN", "start": 10, "end": 20}],
            "My PAN is QWERT1234Z.",
        )


def test_missing_placeholder_fails():
    with pytest.raises(MaskValidationError):
        validate_masked_output(
            "My PAN is QWERT1234Z.",
            [{"entity_type": "PAN", "start": 10, "end": 20}],
            "My PAN is removed.",
        )


def test_invalid_detection_positions_fail():
    with pytest.raises(MaskValidationError):
        validate_masked_output(
            "My PAN is QWERT1234Z.",
            [{"entity_type": "PAN", "start": -1, "end": 10}],
            "My PAN is [PAN_1].",
        )

    with pytest.raises(MaskValidationError):
        validate_masked_output(
            "My PAN is QWERT1234Z.",
            [{"entity_type": "PAN", "start": 10, "end": 99}],
            "My PAN is [PAN_1].",
        )


def test_overlapping_detection_positions_fail():
    with pytest.raises(MaskValidationError):
        validate_masked_output(
            "My bank account is 123456789012.",
            [
                {"entity_type": "BANK_ACCOUNT", "start": 19, "end": 31},
                {"entity_type": "AADHAAR", "start": 19, "end": 31},
            ],
            "My bank account is [BANK_ACCOUNT_1].",
        )


def test_no_detections_passes_unchanged():
    text = "Hello, how are you?"
    validate_masked_output(text, [], text)
