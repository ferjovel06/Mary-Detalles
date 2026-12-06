import re


TIME_RANGE = re.compile(
    r"(?<!\d)(\d{1,2}):([0-5]\d)\s*([ap]\.?\s*m\.?)?\s*(?:[-–—]|\ba\b)\s*"
    r"(\d{1,2}):([0-5]\d)\s*([ap]\.?\s*m\.?)?(?!\d)",
    re.IGNORECASE,
)


def normalize_hours(value):
    """Format clock ranges in 24-hour time while preserving days and exceptions."""
    def format_range(match):
        times = []
        fields = match.groups()
        for hour, minutes, period in (fields[:3], fields[3:]):
            hour = int(hour)
            if period:
                if not 1 <= hour <= 12:
                    return match.group()
                hour = hour % 12 + (12 if period[0].lower() == "p" else 0)
            elif hour > 23:
                return match.group()
            times.append(f"{hour:02d}:{minutes}")
        return "–".join(times) + (" " if match.group().endswith(" ") else "")

    return TIME_RANGE.sub(format_range, value.strip())


def normalize_branch_phone(value):
    digits = re.sub(r"[\s()+-]", "", value)
    if re.fullmatch(r"(?:505)?[0-9]{8}", digits):
        local = digits[-8:]
        return f"+505 {local[:4]} {local[4:]}"
    return value.strip()


def format_weekly_hours(hours):
    """Group consecutive days that share opening and closing times."""
    groups = []
    for hour in hours:
        if groups and groups[-1][-1].dia + 1 == hour.dia and (
            groups[-1][-1].apertura, groups[-1][-1].cierre
        ) == (hour.apertura, hour.cierre):
            groups[-1].append(hour)
        else:
            groups.append([hour])

    labels = []
    for group in groups:
        first, last = group[0], group[-1]
        days = first.get_dia_display()
        if first.dia != last.dia:
            days += " a " + last.get_dia_display().lower()
        labels.append(f"{days} · {first.apertura:%H:%M}–{first.cierre:%H:%M}")
    return "; ".join(labels)
