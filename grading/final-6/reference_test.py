from semver import Version


def test_new_token_replaces_the_old_one():
    version = Version.parse("3.4.5-rc.2")
    assert str(version.bump_prerelease("beta")) == "3.4.5-beta.1"
