# Contributing a script

Thank you for adding to Heydrun. These rules keep the collection safe and working, script by
script, as it grows.

## One script per pull request

Each pull request adds, updates or removes **one** script, in `scripts/`. That keeps every change
small enough to read in full, which matters: a script is code that runs on other people's phones.

## Starting

```
python tools/heydrun_scripts.py new myscript
```

writes `scripts/myscript.hex` with a header to fill in. Write the script as
[Heydrun's scripting guide](https://dev.terrible.fail/heydrun/docs/scripting/) describes, and try it
in Heydrun with **Import file** or **Paste**.

## The header

Every script starts with its metadata, one `; @key value` comment a line, before any code:

```
; @name myscript
; @version 1.0.0
; @description What it does, in one sentence.
; @author Your Name
; @license GPL-3.0-or-later
; @commands myscript
; @uses http
```

| key | | |
|---|---|---|
| `@name` | required | 1 to 32 of a-z, 0-9 and `_`, the same as the file name without `.hex` |
| `@version` | required | major.minor.patch, such as `1.0.0`; raise it with every change |
| `@summary` | required | a short phrase, at most 60 characters and with no full stop, shown after the name in Browse scripts and on the site's list, such as `Roll dice, such as 2d6` |
| `@description` | required | one sentence, at most 200 characters, shown in Heydrun and on the site |
| `@author` | required | a line for each author; keep the original author when you update someone's script |
| `@license` | required | an open-source licence, by SPDX id: GPL-3.0-or-later, MIT, Apache-2.0, BSD-3-Clause and the others `lint` lists |
| `@category` | required | what it is, one or more of: `fun`, `games`, `text` (text effects), `tools`, `channel` (channel moderation), `media` (music and media); Browse scripts and the site group scripts by it |
| `@commands` | if any | the commands it adds, without the slash |
| `@uses` | if any | what it reaches beyond Heydrun: `http` (the internet), `files` (a file you pick), `notify` (notifications), `raw` (raw IRC lines), `age` (encrypted game messages) |
| `@homepage` | optional | where to read more |
| `@minheydrun` | optional | the oldest Heydrun version it works with |
| `@option` | optional | an option on the Scripts screen and in `/set`: `; @option %name on Label` (a switch, `on` or `off`), `number=5` (a number) or `text="Hello"` (text), then its label |
| `@help` | optional | what one of its commands does, for `/help`: `; @help mycmd What it does`; a line a command |

Heydrun shows `@uses` before anyone installs the script, and `lint` fails a script that uses
something without saying so.

## Checking

```
python tools/heydrun_scripts.py lint
```

checks every script's header, licence, size (64 KB at most), line endings and `@uses`. A pull request
also runs it with `--base`, which checks that only one script changed and its version went up, and
loads every script in Heydrun's own engine.

## What isn't accepted

- Anything that sends what people read or type somewhere they didn't choose: a script that contacts
  a server must let the user choose it, as translate does, and say so in its description.
- Scripts that hide what they do, or download code to run.
- Scripts that annoy a channel by default: flooding, auto-replies, colour on everything.
- Copies of another script with small changes: improve that one instead.
- Text that isn't English. Translations of a script's messages are welcome once Heydrun supports them.

## Updating someone else's script

Ask its author first, in an issue or by mentioning them, unless it's a fix for something broken.
Raise `@version`, keep the `@author` lines, and add yours.

## Removing a script

Say why in `removed.json`, in the same pull request:

```json
[{ "name": "myscript", "reason": "Replaced by betterscript." }]
```

Add `"critical": true` for a script that's harmful, so Heydrun warns anyone who has it.

## Commit messages

`New script myscript: what it does`, `myscript 1.1.0: what changed`, or
`Remove myscript: why`.
