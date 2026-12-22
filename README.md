# MergeCase

[Leia em português](README.pt-BR.md)

One branch adds `Guide.md`. Another adds `guide.md`. Both check out on their own. Git can merge them cleanly, but a case-insensitive file system cannot keep both files in the same folder.

MergeCase simulates the merge and checks the file and folder names in all three trees. You can see which issues were already in the target branch, which came from the incoming branch, and which appeared only when the branches met.

## Try it in a minute

Use Python 3.10+ and Git 2.38+. In the folder containing this README, run the example directly. It creates three commits in a temporary repository and removes it when done. You do not need a GitHub account, a token, or a project to test.

```console
$ python -m mergecase demo
Git simulated a clean merge.

Only in the merge  [FILE_ALIAS]
  'Guide.md'
  'guide.md'
  If the file system treats 'G' and 'g' alike, these names collide.
  Try renaming 'guide.md' to 'Setup.md'.

The demo exits with code 1 because it found the collision.
```

On Windows, use `py` if the Python launcher is available. On Linux or macOS, the command may be `python3`. For Brazilian Portuguese, add `--lang pt-BR`.

## Check your branches

Suppose you want to bring your latest commit into `main`. Replace `../my-project` with a local repository that has both revisions.

```sh
python -m mergecase preview main HEAD --repo ../my-project
```

The **first** revision receives the changes. The second defaults to `HEAD`. Reversing them changes which problems count as new. Changes you have staged or left in the working directory are outside the preview.

Installation uses setuptools 77.0.3 or newer. To install the command in your current Python environment, run `python -m pip install .` here. You can then run these commands inside your own repository.

| Command | Use it to |
| --- | --- |
| `mergecase scan HEAD` | Check one commit, even in a shallow clone. |
| `mergecase preview main` | Check what bringing `HEAD` into `main` would change. |
| `mergecase preview main feature --strict` | Fail on every finding, including existing ones. |
| `mergecase preview main feature --json` | Get a JSON report for a script. |

## Read a report

A result refers to one rule and its participating paths. If a third spelling joins an old pair, the new group can count as a new issue. Only groups present in the merged tree appear in the report.

| JSON origin | Where the issue occurs | Fails by default |
| --- | --- | --- |
| `combined` | Only in the merged result as a group | Yes |
| `topic` | In the incoming branch and the result | Yes |
| `target` | In the target branch and the result | No |
| `both` | In both branches and the result | No |
| `scan` | In the single commit you checked | Yes |

| Exit code | Meaning |
| --- | --- |
| `0` | The check passed. Inherited issues may remain. |
| `1` | At least one finding failed the check. |
| `2` | The command could not complete the check. |
| `3` | Git reported a merge conflict. MergeCase skipped the path checks. |

With valid arguments, `--json` emits one object with `schema`, `mode`, `exit` and either `findings` plus `blocking`, or `error`. Match rules by `code` and `origin`. Human messages vary by language.

## What it checks

- `FILE_ALIAS`, `DIR_ALIAS`, `FILE_DIR` flag names that can coincide, including implicit folders such as `Img/a` and `img/b`. A trailing slash in a text report marks a folder.
- `DEVICE`, `CHAR`, `TAIL` flag Windows device names, forbidden characters, and names ending in spaces or dots. Even `aux.txt` uses a [reserved Windows name](https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file).
- `ENCODING` flags names that are not valid UTF-8. The terminal escapes control characters and shows Unicode escapes in collision groups so visually identical names can be distinguished.

## Limits

For `preview`, use a complete local clone. MergeCase runs [git merge-tree](https://git-scm.com/docs/git-merge-tree) in a temporary bare repository that reads the source object store. Git may read file contents to compute the merge. The name checks use paths. The simulation leaves the source index and working tree alone. It uses default Git settings, so custom merge drivers or local settings can change the real result. The reported merge tree ID may disappear with the temporary repository.

The checks combine Unicode normalization, case folding and trimming of trailing spaces and dots. This approximates common file systems. A finding can be harmless on a particular volume. A clean report does not test path length, imports, symlink targets, branch names, or an actual checkout on Windows or macOS.

## Tests and contributions

Run `python -m unittest discover -s tests -v`. For a false positive or a missed collision, include your OS, the Python and Git versions and the smallest set of example names that reproduces it. Replace private names with made-up ones that still trigger the issue.

[MIT license](LICENSE)
