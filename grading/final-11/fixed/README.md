# File access

Decides which shared folders a group of people can open.

Each rule is `(effect, group, folder)`, where the effect is `allow` or `deny`. A rule covers its folder and everything inside it.

- If no rule matches, the folder can't be opened.
- A deny rule beats an allow rule, whatever order they are listed in.
