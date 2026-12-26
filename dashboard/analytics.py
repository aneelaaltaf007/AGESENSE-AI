import history_store as hs
from collections import Counter

AGE_GROUPS = [
    "0-6", "7-12", "13-19", "20-25",
    "26-32", "33-45", "46-60", "61+"
]


def get_age_group(age):
    """Convert a numeric age or existing age-group label into a group."""
    value = str(age).strip().replace(" ", "")

    if value in AGE_GROUPS:
        return value

    try:
        number = int(float(value))
    except (ValueError, TypeError):
        return None

    if number <= 6:
        return "0-6"
    if number <= 12:
        return "7-12"
    if number <= 19:
        return "13-19"
    if number <= 25:
        return "20-25"
    if number <= 32:
        return "26-32"
    if number <= 45:
        return "33-45"
    if number <= 60:
        return "46-60"
    return "61+"


def get_dashboard_stats(user):
    """Calculate dashboard statistics from existing scan history."""
    all_scans = hs.load(user)

    active_scans = [
        scan for scan in all_scans
        if not scan.get("archived", False)
    ]

    people = [
        person
        for scan in active_scans
        for person in scan.get("people", [])
    ]

    age_counts = Counter(
        group
        for person in people
        if (group := get_age_group(person.get("age"))) is not None
    )

    gender_counts = Counter(
        str(person.get("gender", "Unknown"))
        for person in people
    )

    return {
        "total_scans": len(active_scans),
        "total_faces": len(people),
        "age_distribution": {
            group: age_counts.get(group, 0)
            for group in AGE_GROUPS
        },
        "gender_distribution": dict(gender_counts),
        "recent_scans": active_scans[:5],
        "pinned_scans": sum(
            1 for scan in active_scans if scan.get("pinned", False)
        ),
        "archived_scans": len(all_scans) - len(active_scans),
    }
