import pytest

from semver import Version


def test_should_bump_major():
    assert str(Version.parse("3.4.5").bump_major()) == "4.0.0"


def test_should_bump_minor():
    assert str(Version.parse("3.4.5").bump_minor()) == "3.5.0"


def test_should_bump_patch():
    assert str(Version.parse("3.4.5-rc.1").bump_patch()) == "3.4.6"


def test_should_bump_prerelease():
    assert str(Version.parse("3.4.5-rc.1+build.1").bump_prerelease()) == "3.4.5-rc.2"


def test_should_bump_patch_and_prerelease_with_token():
    version = Version.parse("3.4.5-dev.1")
    assert str(version.bump_patch().bump_prerelease("dev")) == "3.4.6-dev.1"


def test_should_bump_prerelease_nonnumeric():
    assert str(Version.parse("3.4.5-rc9").bump_prerelease()) == "3.4.5-rc9.0"


def test_should_bump_prerelease_bump_patch():
    version = Version.parse("3.4.5")
    assert str(version.bump_prerelease(bump_when_empty=True)) == "3.4.6-rc.1"


def test_should_refuse_an_invalid_version():
    with pytest.raises(ValueError):
        Version.parse("3.4")
