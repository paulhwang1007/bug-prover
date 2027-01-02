"""Access rules for shared folders."""


def covers(folder, path):
    """Return True if path is the folder itself or something inside it."""
    folder = folder.rstrip("/")
    return path == folder or path.startswith(folder + "/")


def can_open(group, path, rules):
    """Return True if the rules let a group open a path."""
    for effect, rule_group, folder in rules:
        if rule_group == group and covers(folder, path):
            return effect == "allow"
    return False
