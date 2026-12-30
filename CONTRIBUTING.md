# Contributing

Bug reports, ideas and pull requests are welcome. For anything bigger than a small fix, please
open an issue first, so we can agree on the approach before you spend time on it.

## Set up

You need Python 3.10 or newer.

```shell
git clone https://github.com/asma-hachaichi/toolshift
cd toolshift
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m pytest -q
```

The tests need no API key and never call a model: a scripted stand-in answers instead.

To try a change for real, follow [`examples/helpdesk`](examples/helpdesk/README.md).
`snapshot`, `diff`, `check` and `record` are free. `run` and `calibrate` call the model, on your
own API credit or Claude plan; they print how many runs they plan before they start.

## Where things are

| Path | What it does |
| --- | --- |
| `src/toolshift/cli.py` | The commands |
| `src/toolshift/snapshot.py`, `diff.py` | Save a server's tools, compare two saves |
| `src/toolshift/runner.py`, `claude_code.py` | The two ways to call the model |
| `src/toolshift/stats.py`, `report.py` | The verdicts, and the report a reviewer reads |
| `action.yml`, `action/` | The GitHub Action: the one to list, and its two halves |
| `skills/toolshift-cases/` | The skill that drafts test cases |

## Pull requests

- Add a test for any change in behavior. GitHub runs the suite on Python 3.10 and 3.14.
- If users would notice the change, add a line to `CHANGELOG.md` under `## Unreleased`, at the
  top. Add that heading if it is not there.
- Use full `https://` links in `README.md`: it is also the PyPI page. A test checks this.
- Leave the version number alone, including `@v...` in `examples/workflows`. It changes at
  release.
- toolshift also checks its own pull requests. It comments only if you change the tools in
  `examples/selftest/server.json`.

### Changing the GitHub Action

The Action is two workflows for one reason: **the job that runs a pull request's code must never
hold the key that calls the model.** Please keep it that way:

- `action/snapshot` runs the pull request's code, so it takes no secret.
- `action/evaluate` holds the key, so it never checks out or runs the pull request's code, and
  it treats the files it downloads as untrusted.
- `action.yml` at the top is what the GitHub Marketplace lists. It calls one of the two, and its
  first step refuses a model key on a pull request. Give it any new input the two actions get.

On your pull request, GitHub runs `action/snapshot` as you changed it but `action/evaluate` as it
is on `main`. A change to `action/evaluate` is therefore not tried out until it is merged, so
cover `github.py` in `tests/test_github_helper.py`.

## Releasing (maintainer)

1. Set the version in `src/toolshift/__init__.py` and in both files in `examples/workflows`, and
   rename `## Unreleased` in `CHANGELOG.md` to that version.
2. Merge to `main`, then push a tag such as `v0.4.3`. The `release` workflow tests it, publishes
   it to PyPI and creates the GitHub release.
