"""Checks that every scene has a clip selected by the strict tag-matching pipeline."""


def validate_footage_entries(entries):
    if not isinstance(entries, list) or not entries:
        raise ValueError("footage list is empty or invalid")
    for index, item in enumerate(entries):
        if not isinstance(item, dict):
            raise ValueError("scene %d has an invalid footage record" % index)
        if item.get("found") is not True:
            raise ValueError("scene %d has no matching clip" % index)
        if item.get("tag_checked") is not True or item.get("judge_status") != "tag_matched":
            raise ValueError("scene %d was not selected by strict subject-tag matching" % index)
    return True
