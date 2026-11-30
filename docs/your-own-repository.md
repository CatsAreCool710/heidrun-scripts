# Your own script repository

You can keep scripts in a repository of your own, for yourself, your channel or your network, and
anyone can add it in Heydrun beside the main one. Scripts you send to
[heydrun-scripts](https://github.com/CatsAreCool710/heydrun-scripts) are reviewed and reach everyone
by default; your own repository is yours to run.

## Making one

1. On GitHub, open [heydrun-scripts-template](https://github.com/CatsAreCool710/heydrun-scripts-template)
   and choose **Use this template**. It has the tool, the checks and the publishing workflow, and an
   empty `scripts/` for yours. It's made from this repository by `python tools/make_template.py`, so
   the two stay alike.
2. Write scripts as [CONTRIBUTING.md](../CONTRIBUTING.md) describes, starting each with
   `python tools/heydrun_scripts.py new <name>`, and check them with `lint`.
3. Publish the catalogue somewhere that serves files over HTTPS:
   - **GitHub Pages:** copy `templates/pages.yml` to `.github/workflows/pages.yml`, and in the
     repository's settings, under Pages, choose GitHub Actions. Each push to main publishes it, at
     `https://<you>.github.io/<repository>/index.json`.
   - **Any web server:** run `python tools/heydrun_scripts.py build <folder>` and copy the folder up.
4. In Heydrun, open **Settings**, **Scripts**, **Repositories**, choose **Add**, and give the address
   of your `index.json`.

## Keeping it safe

- Keep the checks: `.github/workflows/check.yml` lints every pull request read-only.
- Protect main: require a pull request and a review, and add a CODEOWNERS file naming who reviews.
- Read every change in full before merging. A script runs on the phones of everyone who installs it.

## The format

[catalogue-format.md](catalogue-format.md) describes `index.json`, should you build it some other way.
