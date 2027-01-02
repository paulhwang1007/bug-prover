"""Version handling by a semver compatible version class."""

import re
from typing import ClassVar, Optional, Pattern, SupportsInt, Tuple, Union


class Version:
    """
    A semver compatible version class.

    See specification at https://semver.org.

    :param major: version when you make incompatible API changes.
    :param minor: version when you add functionality in a backwards-compatible manner.
    :param patch: version when you make backwards-compatible bug fixes.
    :param prerelease: an optional prerelease string
    :param build: an optional build string
    """

    __slots__ = ("_major", "_minor", "_patch", "_prerelease", "_build")

    #: The names of the different parts of a version
    NAMES: ClassVar[Tuple[str, ...]] = tuple([item[1:] for item in __slots__])

    #: Regex for number in a prerelease
    _LAST_PRERELEASE: ClassVar[Pattern[str]] = re.compile(r"^(.*\.)?(\d+)$")
    #: Regex for a semver version
    _REGEX: ClassVar[Pattern[str]] = re.compile(
        r"""
            ^
            (?P<major>0|[1-9]\d*)
            \.
            (?P<minor>0|[1-9]\d*)
            \.
            (?P<patch>0|[1-9]\d*)
            (?:-(?P<prerelease>
                (?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)
                (?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*
            ))?
            (?:\+(?P<build>
                [0-9a-zA-Z-]+
                (?:\.[0-9a-zA-Z-]+)*
            ))?
            \Z
        """,
        re.VERBOSE | re.ASCII,
    )

    def __init__(
        self,
        major: SupportsInt,
        minor: SupportsInt = 0,
        patch: SupportsInt = 0,
        prerelease: Optional[Union[str, int]] = None,
        build: Optional[Union[str, int]] = None,
    ):
        # Build a dictionary of the arguments except prerelease and build
        version_parts = {"major": int(major), "minor": int(minor), "patch": int(patch)}

        for name, value in version_parts.items():
            if value < 0:
                raise ValueError(
                    "{!r} is negative. A version can only be positive.".format(name)
                )

        self._major = version_parts["major"]
        self._minor = version_parts["minor"]
        self._patch = version_parts["patch"]
        self._prerelease = None if prerelease is None else str(prerelease)
        self._build = None if build is None else str(build)

    @property
    def major(self) -> int:
        """The major part of a version (read-only)."""
        return self._major

    @property
    def minor(self) -> int:
        """The minor part of a version (read-only)."""
        return self._minor

    @property
    def patch(self) -> int:
        """The patch part of a version (read-only)."""
        return self._patch

    @property
    def prerelease(self) -> Optional[str]:
        """The prerelease part of a version (read-only)."""
        return self._prerelease

    @property
    def build(self) -> Optional[str]:
        """The build part of a version (read-only)."""
        return self._build

    def to_tuple(self) -> tuple:
        """
        Convert the Version object to a tuple.

        :return: a tuple with all the parts

        >>> Version(5, 3, 1).to_tuple()
        (5, 3, 1, None, None)
        """
        return (self.major, self.minor, self.patch, self.prerelease, self.build)

    def to_dict(self) -> dict:
        """
        Convert the Version object to an dict.

        :return: an dict with the keys in the order ``major``, ``minor``,
          ``patch``, ``prerelease``, and ``build``.

        >>> Version(3, 2, 1).to_dict()
        {'major': 3, 'minor': 2, 'patch': 1, 'prerelease': None, 'build': None}
        """
        return dict(
            major=self.major,
            minor=self.minor,
            patch=self.patch,
            prerelease=self.prerelease,
            build=self.build,
        )

    @staticmethod
    def _increment_prerelease(string: str) -> str:
        """
        Check if the last part of a dot-separated string is numeric. If yes,
        increase them. Else, add '.0'

        :param string: the prerelease version to increment
        :return: the incremented string
        """
        match = Version._LAST_PRERELEASE.search(string)
        if match:
            next_ = str(int(match.group(2)) + 1)
            string = match.group(1) + next_ if match.group(1) else next_
        else:
            string += ".0"
        return string

    def bump_major(self) -> "Version":
        """
        Raise the major part of the version, return a new object but leave self
        untouched.

        :return: new object with the raised major part

        >>> ver = Version.parse("3.4.5")
        >>> ver.bump_major()
        Version(major=4, minor=0, patch=0, prerelease=None, build=None)
        """
        cls = type(self)
        return cls(self._major + 1)

    def bump_minor(self) -> "Version":
        """
        Raise the minor part of the version, return a new object but leave self
        untouched.

        :return: new object with the raised minor part

        >>> ver = Version.parse("3.4.5")
        >>> ver.bump_minor()
        Version(major=3, minor=5, patch=0, prerelease=None, build=None)
        """
        cls = type(self)
        return cls(self._major, self._minor + 1)

    def bump_patch(self) -> "Version":
        """
        Raise the patch part of the version, return a new object but leave self
        untouched.

        :return: new object with the raised patch part

        >>> ver = Version.parse("3.4.5")
        >>> ver.bump_patch()
        Version(major=3, minor=4, patch=6, prerelease=None, build=None)
        """
        cls = type(self)
        return cls(self._major, self._minor, self._patch + 1)

    def bump_prerelease(
        self,
        token: Optional[str] = "rc",
        bump_when_empty: Optional[bool] = False
    ) -> "Version":
        """
        Raise the prerelease part of the version, return a new object but leave
        self untouched.

        :param token: defaults to ``'rc'``
        :param bump_when_empty: if true, also raise the patch part of a version
            that has no prerelease, so that the result is a newer version
        :return: new :class:`Version` object with the raised prerelease part.
            The original object is not modified.

        >>> ver = Version.parse("3.4.5")
        >>> ver.bump_prerelease().prerelease
        'rc.1'
        >>> ver.bump_prerelease('').prerelease
        '1'
        >>> ver.bump_prerelease(None).prerelease
        'rc.1'
        >>> str(ver.bump_prerelease(bump_when_empty=True))
        '3.4.6-rc.1'
        """
        cls = type(self)
        patch = self._patch
        if self._prerelease is not None:
            prerelease = cls._increment_prerelease(self._prerelease)
        else:
            if bump_when_empty:
                patch += 1
            if token == "":
                prerelease = "1"
            elif token is None:
                prerelease = "rc.1"
            else:
                prerelease = str(token) + ".1"

        return cls(self._major, self._minor, patch, prerelease)

    def __repr__(self) -> str:
        s = ", ".join("%s=%r" % (key, val) for key, val in self.to_dict().items())
        return "%s(%s)" % (type(self).__name__, s)

    def __str__(self) -> str:
        version = "%d.%d.%d" % (self.major, self.minor, self.patch)
        if self.prerelease:
            version += "-%s" % self.prerelease
        if self.build:
            version += "+%s" % self.build
        return version

    @classmethod
    def parse(cls, version: str) -> "Version":
        """
        Parse version string to a Version instance.

        :param version: version string
        :return: a new :class:`Version` instance
        :raises ValueError: if version is invalid
        :raises TypeError: if version contains the wrong type

        >>> Version.parse('3.4.5-pre.2+build.4')
        Version(major=3, minor=4, patch=5, \
prerelease='pre.2', build='build.4')
        """
        if not isinstance(version, str):
            raise TypeError("not expecting type '%s'" % type(version))
        match = cls._REGEX.match(version)
        if match is None:
            raise ValueError(f"{version} is not valid SemVer string")
        return cls(**match.groupdict())
