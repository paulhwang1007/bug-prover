"""The list of shared folders that a group sees."""

from access import can_open


def visible_folders(group, folders, rules):
    """Return the folders a group can open, in alphabetical order."""
    return sorted(folder for folder in folders if can_open(group, folder, rules))
