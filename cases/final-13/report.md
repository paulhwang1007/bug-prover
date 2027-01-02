# Variable from the environment is ignored inside a value

On our server, `HOST` is set to `example.org`. Our `.env` file has `HOST=localhost` for development and `URL=http://${HOST}`, and the URL came out with localhost in it. The README says python-dotenv does "**Not override** existing environment variables", so it should use example.org. It looks like the code reads the file's own values last, so they win.

**To reproduce:** `os.environ["HOST"] = "example.org"; dotenv_values(stream=StringIO("HOST=localhost\nURL=http://${HOST}"))["URL"]`
**Expected:** `"http://example.org"`
**Actual:** `"http://localhost"`
