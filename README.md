# Free Resources

A curated collection of free learning resources (courses, books, tutorials, tools) on statistics,
psychometrics, mathematics, machine learning, neuroscience/EEG, programming and scientific writing.

**Site:** <https://giorgioarcara.github.io/free-resources/>

Built with [Quarto](https://quarto.org/). The whole site is generated from one file,
[`resources.yml`](resources.yml).

## Add a resource

1. Open `resources.yml` (you can edit it on GitHub: click the pencil icon).
2. Copy an existing block under `resources:` and fill it in:

   ```yaml
     - title: Learning statistics with R
       url: https://learningstatisticswithr.com/
       description: A free book to learn statistics with R, for psychology students.
       author: Danielle Navarro          # optional
       type: Book                        # exactly one, from vocabulary.type
       topics: [Statistics, R]           # one or more, from vocabulary.topic
       language: English                 # from vocabulary.language
       tags: [Beginner, Exercises]       # optional, free-form
   ```

3. Commit and push. GitHub Actions validates the file, rebuilds the site and publishes it.

- `type`, `topics` and `language` must use values listed under `vocabulary:`. To add a new topic,
  add it to `vocabulary.topic` first.
- `tags` are free: any new tag gets its own page automatically.
- A new controlled grouping (e.g. `level: [Beginner, Intermediate, Advanced]`) can be added under
  `vocabulary:`. It gets its own sidebar section without touching any other file.

If something is wrong (an unknown tag, a missing field, a duplicate URL), the build stops and names the
entry and field to fix. The error appears in the Actions log, or in your terminal when you build locally.

## Remove a resource

Resources are never just deleted: they are archived in [`removed_resources.yml`](removed_resources.yml)
with the date and the reason, so you keep track of what was removed and why. The archive is not shown on
the site.

```bash
.venv/bin/python scripts/remove_resource.py "<title or url>" --reason "Link dead (404), no new location"
```

This cuts the block from `resources.yml` (leaving everything else untouched) and appends it to
`removed_resources.yml` with `removed: <today>` and `reason: ...`. Add `--dry-run` to preview it first.
You can also move the block by hand: paste it under `removed:` and add the `removed:` and `reason:` lines.
The build stops if an archived entry has no reason or no date. To restore a resource, move its block
back and delete those two lines.

## Work locally

One-time setup (needs Quarto and Python 3):

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Then:

```bash
quarto preview                               # live preview; restart it after editing resources.yml
.venv/bin/python scripts/check_links.py      # check all links
```

The scripts switch to `.venv` automatically when you run them with the system `python3`.

## Link checker

`scripts/check_links.py` tests every URL in `resources.yml` and writes a dated report to `link-check/`:

- `link_check_YYYY-MM-DD.md`: the links that need attention, grouped as **Broken** (fix or remove),
  **Check manually** (the site blocks bots; often fine in a browser) and **Moved** (redirects to another
  domain).
- `link_check_YYYY-MM-DD.csv`: every link with its HTTP status.

Options: `--file`, `--out`, `--timeout`, `--workers`. The exit code is 1 when any link is broken.
On GitHub the check runs on the 1st of every month and opens an issue listing the broken links.
You can also start it by hand from the Actions tab: *Monthly link check* → *Run workflow*.

## Project layout

| Path | What it is |
|---|---|
| `resources.yml` | **The data: the only file you normally edit** |
| `index.qmd`, `contribute.qmd`, `license.qmd` | Static pages |
| `scripts/build_pages.py` | Validates `resources.yml` and generates `browse/` and `_generated/` (runs automatically before each render) |
| `removed_resources.yml` | Archive of removed resources, with date and reason (not shown on the site) |
| `scripts/check_links.py` | Link checker |
| `scripts/remove_resource.py` | Moves a resource to the archive |
| `browse/`, `_generated/` | Generated: don't edit by hand |
| `_quarto.yml`, `styles.css`, `_includes/` | Site configuration and style |
| `.github/workflows/` | Publish on push; monthly link check |

## First-time deployment

1. Create the GitHub repository `free-resources` and push this folder to its `main` branch.
2. Run `quarto publish gh-pages` once locally. This creates the `gh-pages` branch and `_publish.yml`;
   commit `_publish.yml`.
3. In the repository settings, go to *Pages* and set the source to *Deploy from a branch* → `gh-pages` / root.
4. In *Settings → Actions → General → Workflow permissions*, choose *Read and write permissions*.

After that, every push to `main` republishes the site.

## License

- Content (the list, the descriptions and the site text): [CC BY 4.0](LICENSE)
- Code (scripts and configuration): [MIT](LICENSE-CODE)

Linked resources belong to their authors and keep their own licenses. This site only links to them.
