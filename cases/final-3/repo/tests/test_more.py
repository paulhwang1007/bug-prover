from unittest import TestCase

import more_itertools as mi


class UniqueToEachTests(TestCase):
    """Tests for ``unique_to_each()``"""

    def test_all_unique(self):
        """When all the input iterables are unique the output should match
        the input."""
        iterables = [[1, 2], [3, 4, 5], [6, 7, 8]]
        self.assertEqual(mi.unique_to_each(*iterables), iterables)

    def test_mixed(self):
        """When the input iterables contain different types the function should
        still behave properly"""
        iterables = ['x', (i for i in range(3)), [1, 2, 3], tuple()]
        self.assertEqual(mi.unique_to_each(*iterables), [['x'], [0], [3], []])


class SplitIntoTests(TestCase):
    def test_sizes(self):
        actual = list(mi.split_into([1, 2, 3, 4, 5, 6], [1, 2, 3]))
        self.assertEqual(actual, [[1], [2, 3], [4, 5, 6]])


class DistributeTests(TestCase):
    def test_invalid_n(self):
        with self.assertRaises(ValueError):
            mi.distribute(0, [1, 2, 3])

    def test_uneven(self):
        children = mi.distribute(3, [1, 2, 3, 4, 5, 6, 7])
        self.assertEqual([list(c) for c in children], [[1, 4, 7], [2, 5], [3, 6]])
