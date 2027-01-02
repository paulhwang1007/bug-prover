# Can't switch a version from rc to beta

We wanted to go from 3.4.5-rc.2 to a beta release, so we passed "beta" to `bump_prerelease`, but we got 3.4.5-rc.3. The docstring lists `token` as a parameter that only defaults to rc, so "beta" should be used in place of rc. It looks like the code only reads the token when the version has no prerelease part yet.

**To reproduce:** `str(Version.parse("3.4.5-rc.2").bump_prerelease("beta"))`
**Expected:** `"3.4.5-beta.1"`
**Actual:** `"3.4.5-rc.3"`
