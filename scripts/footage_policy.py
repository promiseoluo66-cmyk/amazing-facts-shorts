"""Fail-closed checks for scene footage before rendering."""


def validate_footage_entries(entries):
    """Require one vision-approved clip for every scene; never substitute a neighbour."""
    if not isinstance(entries, list) or not entries:
        raise ValueError("footage list is empty or invalid")
    for index, item in enumerate(entries):
        if not isinstance(item, dict):
            raise ValueError("scene %d has an invalid footage record" % index)
        if item.get("found") is not True:
            raise ValueError("scene %d has no matching clip" % index)
        if item.get("judge_status") != "picked":
            raise ValueError("scene %d was not approved by the visual checker" % index)
    return True
