# idanlevy.com

Personal site for Idan Levy. Static HTML, CSS, and a small theme script. No build step.

The previous version of this repository was an [al-folio](https://github.com/alshedivat/al-folio) Jekyll theme. That theme, its demo posts, and the Ruby toolchain are gone.

## Preview

From the repository root:

```bash
python3 -m http.server 8765
```

Open `http://127.0.0.1:8765/`. Internal links are relative, so the same files also preview from a sub-path. The one exception is `404.html`, which uses absolute `idanlevy.com` URLs so a missing page at any depth still loads its styles and links home.

```bash
python3 scripts/check_site.py
```

checks that required files exist, internal links resolve, images have alt text, and `CNAME` is `idanlevy.com`.

## Deploy

GitHub Pages should keep publishing the **`gh-pages`** branch (the current setup). Do not point Pages at `master`. `master` is the source. Merging to `master` runs `.github/workflows/deploy.yml`, which checks the site and force-pushes the public files to `gh-pages`.

`CNAME` in this repository, and the copy published to `gh-pages`, is `idanlevy.com`. Leave the custom domain set to that. The publish commit includes `CNAME` and `.nojekyll`, so the domain is not cleared and GitHub Pages does not run Jekyll on the output.

Pull requests run the check only. They do not update `idanlevy.com`.

The workflow’s deploy job needs permission to push to `gh-pages` with the default `GITHUB_TOKEN` (`contents: write`). That is the same permission the previous deploy script used.

## Type

No webfont is shipped. The design uses the system sans stack, so text renders immediately in the reader's own UI font.
