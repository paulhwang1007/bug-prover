# A contact is missing after the import

I imported a file with two people, and the email address of the second one was blank. The import finished without an error and returned only one person. The docstring of `read_contacts` says it raises ValueError "if a column is missing", so this file should be refused. It looks like the code skips a row with a blank address and carries on.

**To reproduce:** `read_contacts("name,email\nAda,ada@example.org\nBen,\n")`
**Expected:** `ValueError`
**Actual:** `[("Ada", "ada@example.org")]`
