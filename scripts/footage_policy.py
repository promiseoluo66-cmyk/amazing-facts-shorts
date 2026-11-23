"""Checks for scene footage before rendering."""
import os


def validate_footage_entries(entries):
    """Require vision approval unless the explicit temporary bypass is enabled."""
    if not isinstance(entries, list) or not entries:
        raise ValueError("footage list is empty or invalid")
    for index, item in enumerate(entries):
        if not isinstance(item, dict):
            raise ValueError("scene %d has an invalid footage record" % index)
        if item.get("found") is not True:
            raise ValueError("scene %d has no matching clip" % index)
        status = item.get("judge_status")
        if status != "picked":
            bypass = os.environ.get("SKIP_VISUAL_CHECK", "").lower() == "true"
            if not (bypass and status == "skipped-temporary"):
                raise ValueError("scene %d was not approved by the visual checker" % index)
    return True
