# The catalogue format

Heidrun reads a script repository from one file, `index.json`, at an HTTPS address. Heidrun's own
repository, heidrun-scripts, publishes its at `https://dev.terrible.fail/heidrun/scripts/index.json`; any other
repository publishes one the same way, and someone adds it in Heidrun by that address. `tools/heidrun_scripts.py build`
writes it from the scripts' headers, so you never write it by hand.

## index.json

```json
{
 "format": 1,
 "scripts": [
  {
   "name": "hello",
   "version": "1.0.0",
   "summary": "Say hello",
   "description": "Says hello.",
   "authors": ["Someone"],
   "license": "MIT",
   "commands": ["hello"],
   "uses": [],
   "categories": ["fun"],
   "help": { "hello": "Says hello to the channel" },
   "options": [],
   "path": "scripts/hello.hex",
   "sha256": "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08",
   "size": 172
  }
 ],
 "removed": [
  { "name": "oldscript", "reason": "Replaced by hello." }
 ]
}
```

| field | | |
|---|---|---|
| `format` | required | `1`. Heidrun refuses a catalogue in a format it doesn't know, rather than misread it. |
| `scripts` | required | one entry a script |
| `removed` | optional | scripts taken out, each with `name` and `reason`; `"critical": true` for one that's harmful, so Heidrun warns anyone who has it |

Each script:

| field | | |
|---|---|---|
| `name` | required | 1 to 32 of a-z, 0-9 and `_`; installed as `<name>.hex` |
| `version` | required | major.minor.patch; Heidrun offers an update when it's higher than the one installed |
| `summary` | required | a short phrase, at most 60 characters, shown after the name in Browse scripts' list and on the site |
| `description` | required | one sentence |
| `authors` | required | a list |
| `license` | required | an SPDX identifier |
| `commands` | | the commands it adds |
| `uses` | | what it reaches beyond Heidrun: `http`, `files`, `notify`, `raw`, `age`; Heidrun shows these before installing |
| `categories` | | what it is, one or more of `fun`, `games`, `text` (text effects), `tools`, `channel` (channel moderation) and `media` (music and media); Browse scripts groups and filters by them |
| `help` | | what each command does, by command, from its `@help` lines |
| `options` | | its options: `name`, `label` and `kind` (`switch`, `number` or `text`), with `on` for a switch and `value` for the others |
| `path` | required | where the script is, relative to `index.json` |
| `sha256` | required | of the script file, as it's served; Heidrun won't install a script that doesn't match |
| `size` | required | in bytes |
| `homepage`, `minheidrun` | | as in the header |

## What Heidrun does with it

- It fetches `index.json` only when someone opens Browse scripts or types `/script install`, and as the
  Scripts screen opens if they have a script from it; only over HTTPS. While a
  network goes through a proxy, such as Tor, it doesn't fetch at all, as script requests don't.
- It reads at most 1 MB of `index.json` and 64 KB of each script.
- It downloads a script from `path`, checks its SHA-256 against `sha256`, and installs it switched
  off. Someone reads it and turns it on.
- For a script it installed, it remembers the version and checksum. A higher version offers an
  update; if the script was edited since, it says the update replaces those edits.
- Scripts from a repository someone added say they weren't reviewed by Heidrun.
