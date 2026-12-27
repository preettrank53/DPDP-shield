import re


def has_nearby_label(text: str, start: int, label_pattern: re.Pattern[str]) -> bool:
    line_start = text.rfind("\n", 0, start) + 1
    same_line_before = text[max(line_start, start - 50) : start]
    if label_pattern.search(same_line_before):
        return True

    # Check the immediately preceding line if this match sits at the start of its line
    if line_start > 0 and not text[line_start:start].strip():
        prev_end = line_start - 1
        if prev_end > 0 and text[prev_end - 1] == "\r":
            prev_end -= 1
        prev_start = text.rfind("\n", 0, prev_end) + 1
        prev_line = text[prev_start:prev_end].strip()
        if prev_line and label_pattern.search(prev_line):
            return True

    return False
