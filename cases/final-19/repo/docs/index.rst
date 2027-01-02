Cache implementations
=====================

This module provides caches with a fixed maximum size. When a cache is
full, :meth:`Cache.__setitem__` repeatedly calls :meth:`Cache.popitem`
until there is enough room for the new item. Each class has its own way
to choose the item to discard.

.. autoclass:: LFUCache(maxsize, getsizeof=None)
   :members: popitem

   This class counts how often an item is retrieved, and discards the
   items used least often to make space when necessary.  In case of a
   tie, the least recently used of these items is discarded.

   Inserting or updating a cache item via :meth:`LFUCache.__setitem__`
   also counts as a use of the item.  An update will increment the
   item's use count.

.. autoclass:: LRUCache(maxsize, getsizeof=None)
   :members: popitem

   This class discards the least recently used items first to make
   space when necessary.

   Retrieving an item via :meth:`LRUCache.__getitem__` marks it as
   most recently used, as does inserting or updating it.  Since
   :meth:`items` and :meth:`values` retrieve every item in turn,
   iterating over these views leaves the cache discarding items in
   insertion order.
