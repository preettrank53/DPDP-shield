from app.detectors.pan_detector import find_pan_candidates


def test_find_single_pan_candidate():
    text = "My PAN number is QWERT1234Z"
    matches = find_pan_candidates(text)

    assert len(matches) == 1
    assert matches[0] == {"entity_type": "PAN", "start": 17, "end": 27}


def test_find_lowercase_pan_candidate():
    text = "mera pan qwert1234z hai"
    matches = find_pan_candidates(text)

    assert len(matches) == 1
    assert matches[0] == {"entity_type": "PAN", "start": 9, "end": 19}


def test_find_multiple_pan_candidates():
    text = "Primary PAN QWERT1234Z and secondary pan ASDFG5678H"
    matches = find_pan_candidates(text)

    assert len(matches) == 2
    assert matches[0] == {"entity_type": "PAN", "start": 12, "end": 22}
    assert matches[1] == {"entity_type": "PAN", "start": 41, "end": 51}


def test_find_no_pan_candidates():
    text = "Mera account balance check karna hai"
    assert find_pan_candidates(text) == []


def test_ignore_incomplete_pan_patterns():
    text = "Invalid samples: QWER1234Z QWERT123Z QWERT12345 1234567890"
    assert find_pan_candidates(text) == []


def test_ignore_pan_embedded_in_longer_alphanumeric_string():
    text = "Order ref XQWERT1234Z9 and code 123QWERT1234Z"
    assert find_pan_candidates(text) == []
