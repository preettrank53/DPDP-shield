def mask_text(text: str, detections: list[dict[str, int | str]]) -> str:
    if not detections:
        return text

    validated: list[tuple[int, int, str]] = []
    text_length = len(text)

    for item in detections:
        entity_type = item.get("entity_type")
        start = item.get("start")
        end = item.get("end")

        if not isinstance(entity_type, str) or not entity_type:
            raise ValueError("Invalid entity_type in detection")
        if isinstance(start, bool) or isinstance(end, bool) or not isinstance(start, int) or not isinstance(end, int):
            raise ValueError("Detection start and end must be integers")
        if start < 0 or end > text_length or start >= end:
            raise ValueError("Detection positions are out of bounds")

        validated.append((start, end, entity_type))

    validated.sort(key=lambda span: (span[0], span[1]))

    for index in range(1, len(validated)):
        prev_end = validated[index - 1][1]
        curr_start = validated[index][0]
        if curr_start < prev_end:
            raise ValueError("Overlapping detection positions cannot be masked")

    # Assign placeholder numbers left-to-right per type, then replace right-to-left
    # so earlier character positions do not shift as text length changes.
    type_counts: dict[str, int] = {}
    replacements: list[tuple[int, int, str]] = []
    for start, end, entity_type in validated:
        count = type_counts.get(entity_type, 0) + 1
        type_counts[entity_type] = count
        replacements.append((start, end, f"[{entity_type}_{count}]"))

    masked = text
    for start, end, placeholder in reversed(replacements):
        masked = masked[:start] + placeholder + masked[end:]

    return masked
