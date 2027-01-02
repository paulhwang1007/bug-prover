# Comment after an empty setting becomes its value

Our `.env` file has a token that isn't filled in yet, with a note behind it: `TOKEN= # ask Kim`. The program then used "# ask Kim" as the token. The README says values "can be followed by a comment", so the token should be empty. It looks like the space after the equal sign is dropped before the code looks for the comment.

**To reproduce:** `dotenv_values(stream=StringIO("TOKEN= # ask Kim"))`
**Expected:** `{"TOKEN": ""}`
**Actual:** `{"TOKEN": "# ask Kim"}`
