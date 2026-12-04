# Heidrun scripts

Scripts for [Heidrun](https://dev.terrible.fail/heidrun), an accessible IRC client for Android: games,
text effects, translations and more. Browse them at
[dev.terrible.fail/heidrun/scripts](https://dev.terrible.fail/heidrun/scripts/).

## Installing a script

In Heidrun, open **Settings**, then **Extras**, choose **Manage** under Scripts, and choose **Browse scripts**. Each script says what
it does, who wrote it, its licence, and what it reaches beyond Heidrun, such as the internet. A
script you install starts switched off, so you can read it first; turn it on from the Scripts screen.
When a newer version is out, the same screen offers to update it.

You can also download a script from its page on the site and add it with **Import file**, or paste
one with **Paste**.

## How scripts are kept safe

- Scripts run in Heidrun's sandbox. They can't read your files, your passwords or other apps, and
  everything they can do is in [Heidrun's scripting guide](https://dev.terrible.fail/heidrun/docs/scripting/).
- A script that contacts the internet, opens a file you pick, posts notifications or sends raw IRC
  lines must say so in its header, and the check below fails a script that doesn't. Heidrun shows
  this before you install it.
- Every change comes as a pull request, is checked automatically, and is read by a maintainer before
  it's merged.
- Heidrun downloads scripts from the Heidrun site, not from GitHub, and checks each one against the
  SHA-256 in the catalogue before installing it.
- A script pulled from the catalogue is listed in `removed.json` with the reason, so Heidrun can tell
  anyone who has it.

## Adding or updating a script

See [CONTRIBUTING.md](CONTRIBUTING.md). In short:

```
python tools/heidrun_scripts.py new myscript     # start scripts/myscript.hex
python tools/heidrun_scripts.py lint             # check it
```

Then open a pull request with that one script.

## The catalogue

`python tools/heidrun_scripts.py build <folder>` writes the catalogue: `index.json`, with each
script's metadata and checksum, the scripts themselves, and a page for each. Heidrun's site deploy
builds it into dev.terrible.fail/heidrun/scripts, where Heidrun reads it. Nothing generated is
committed here.

## Licences

Each script names its own open-source licence in its header, by its
[SPDX](https://spdx.org/licenses/) identifier. Anything else in this repository, the tool included,
is under the GNU General Public License, version 3 or later: see [LICENSE](LICENSE).

The first scripts here, imgpaste, translate and whoisfilter, were written by J Samuel for
HexDroid and came to Heidrun with it.
