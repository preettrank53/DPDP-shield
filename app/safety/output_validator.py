class MaskValidationError(Exception):
    pass


def validate_masked_output(
    original_text: str,
    detections: list[dict[str, int | str]],
    masked_text: str,
) -> None:
    if not isinstance(original_text, str) or not isinstance(masked_text, str):
        raise MaskValidationError("Original and masked text must be strings")

    validated: list[tuple[int, int, str]] = []
    text_length = len(original_text)

    for item in detections:
        entity_type = item.get("entity_type")
        start = item.get("start")
        end = item.get("end")

        if not isinstance(entity_type, str) or not entity_type:
            raise MaskValidationError("Invalid entity_type in detection")
        if (
            isinstance(start, bool)
            or isinstance(end, bool)
            or not isinstance(start, int)
            or not isinstance(end, int)
        ):
            raise MaskValidationError("Detection positions must be integers")
        if start < 0 or end > text_length or start >= end:
            raise MaskValidationError("Detection positions are out of bounds")

        validated.append((start, end, entity_type))

    validated.sort(key=lambda span: (span[0], span[1]))

    for index in range(1, len(validated)):
        if validated[index][0] < validated[index - 1][1]:
            raise MaskValidationError("Overlapping detection positions are not allowed")

    if not validated:
        return

    if masked_text == original_text:
        raise MaskValidationError("Masked output matches original text despite detections")

    # Check in memory only; never include raw values in exceptions
    type_counts: dict[str, int] = {}
    for start, end, entity_type in validated:
        count = type_counts.get(entity_type, 0) + 1
        type_counts[entity_type] = count

        original_value = original_text[start:end]
        if original_value in masked_text:
            raise MaskValidationError("Detected sensitive value remained in masked output")

        expected_placeholder = f"[{entity_type}_{count}]"
        if expected_placeholder not in masked_text:
            raise MaskValidationError("Expected masking placeholder missing from output")
