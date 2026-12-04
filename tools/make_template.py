#!/usr/bin/env python3
# Heidrun scripts: writes heidrun-scripts-template, an empty script repository to start your own.
# Copyright (C) 2026 Heidrun contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of the
# GNU General Public License as published by the Free Software Foundation, either version 3 of the
# License, or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without
# even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU
# General Public License for more details.
#
# You should have received a copy of the GNU General Public License along with this program. If
# not, see <https://www.gnu.org/licenses/>.

"""Write the template repository from this one.

    python tools/make_template.py <folder>

The folder gets this repository's tool, its tests, the script template, the format guide, the
checks and the licence, so the template always matches; scripts/ is empty and the Pages workflow
is switched on. Anything already in the folder, apart from .git, is replaced.
"""

import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]

# Copied as they are.
COPIED = [
    "tools/heidrun_scripts.py",
    "tools/test_heidrun_scripts.py",
    "tools/make_template.py",
    "templates/script.hex",
    "docs/catalogue-format.md",
    "LICENSE",
    ".gitattributes",
    ".github/pull_request_template.md",
    ".github/workflows/check.yml",
]

README = """# Your Heidrun scripts

A repository of scripts for [Heidrun](https://dev.terrible.fail/heidrun), an accessible IRC client
for Android: for yourself, your channel or your network. Anyone can add it in Heidrun beside the
main one, [heidrun-scripts](https://github.com/CatsAreCool710/heidrun-scripts).

## Starting

1. Choose **Use this template** on GitHub to make your own copy, and give it a name.
2. In your copy's **Settings**, under **Pages**, choose **GitHub Actions** as the source. Each push
   to main then publishes the catalogue at `https://<you>.github.io/<repository>/index.json`.
3. Change this README to say what your scripts are for.

## Adding a script

```
python tools/heidrun_scripts.py new myscript     # start scripts/myscript.hex
python tools/heidrun_scripts.py lint             # check it
```

Each script's header says what it does, who wrote it, its licence and version, and anything it
reaches beyond Heidrun, such as the internet; `lint` fails a script that leaves something out.
[Heidrun's scripting guide](https://dev.terrible.fail/heidrun/docs/scripting/) has the language.
Raise a script's version each time you change it, so Heidrun offers the update.

## Using it in Heidrun

In Heidrun, open **Settings**, then **Extras**, choose **Manage** under Scripts, and choose **Browse scripts**, then **Repositories and links**, choose **Add**, and give
the address of your `index.json`. Its scripts are listed beside the main repository's.

## Keeping it safe

- Keep the checks: `.github/workflows/check.yml` checks every pull request, read-only.
- Protect main: require a pull request and a review, and add a CODEOWNERS file naming who reviews.
- Read every change in full before merging. A script runs on the phone of everyone who installs it.
- To take a script out, delete it and list it in `removed.json` with the reason, so Heidrun tells
  anyone who has it:

  ```json
  [{"name": "myscript", "reason": "It stopped working with the new API.", "critical": false}]
  ```

## Licences

Each script names its own open-source licence in its header, by its
[SPDX](https://spdx.org/licenses/) identifier. The tool is under the GNU General Public License,
version 3 or later: see [LICENSE](LICENSE).
"""

CODEOWNERS = """# Who reviews changes. Name yourself, or your team, before protecting main:
# *       @your-name
"""


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__.strip())
        return 2
    out = pathlib.Path(argv[1]).resolve()
    if out == ROOT or ROOT in out.parents:
        print("Write the template outside this repository.")
        return 2
    out.mkdir(parents=True, exist_ok=True)
    for child in out.iterdir():
        if child.name == ".git":
            continue
        shutil.rmtree(child) if child.is_dir() else child.unlink()
    for rel in COPIED:
        dest = out / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, dest)
    # The Pages workflow, on from the start.
    (out / ".github/workflows/pages.yml").write_bytes((ROOT / "templates/pages.yml").read_bytes())
    (out / "templates/pages.yml").write_bytes((ROOT / "templates/pages.yml").read_bytes())
    (out / "scripts").mkdir()
    (out / "scripts/.gitkeep").write_text("", encoding="utf-8")
    (out / "removed.json").write_text("[]\n", encoding="utf-8", newline="\n")
    (out / "README.md").write_text(README, encoding="utf-8", newline="\n")
    (out / ".github/CODEOWNERS").write_text(CODEOWNERS, encoding="utf-8", newline="\n")
    print(f"Wrote the template to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
