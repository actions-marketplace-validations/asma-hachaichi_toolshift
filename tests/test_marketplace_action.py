"""The top-level action.yml, the one the GitHub Marketplace lists.

It hands over to action/snapshot or action/evaluate. What matters most: a job that holds a model
key must stop before a pull request's code runs in it.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).parent.parent
KEYS = {"anthropic-api-key", "claude-code-oauth-token"}


def load(path):
    return yaml.safe_load((ROOT / path).read_text(encoding="utf-8"))


TOP = load("action.yml")
STEPS = TOP["runs"]["steps"]
SNAPSHOT = load("action/snapshot/action.yml")["inputs"]
EVALUATE = load("action/evaluate/action.yml")["inputs"]
# Left out on purpose: the default works, and a stronger token has no place in a pull request job
EVALUATE.pop("github-token")


def holds(condition, event, given=()):
    """Work out a GitHub `if:` that uses only ==, !=, &&, || and brackets."""
    python = condition.replace("github.event_name", repr(event))
    python = re.sub(r"\b(?:inputs|env)\.([\w-]+)", lambda m: repr("x" * (m[1] in given)), python)
    return eval(python.replace("&&", " and ").replace("||", " or "), {"__builtins__": {}})


@pytest.mark.parametrize("key", sorted(KEYS | {k.replace("-", "_").upper() for k in KEYS}))
def test_the_first_step_stops_a_pull_request_job_that_holds_a_key(key):
    check = STEPS[0]
    assert set(check) == {"name", "if", "shell", "run"}  # no continue-on-error
    assert check["run"].rstrip().endswith("\nexit 1")
    assert holds(check["if"], "pull_request", [key])
    assert holds(check["if"], "pull_request_target", [key])
    assert not holds(check["if"], "pull_request")
    assert not holds(check["if"], "workflow_run", [key])


def test_each_workflow_gets_its_own_half_and_nothing_else_runs():
    assert [step["uses"] for step in STEPS[1:]] == ["$/action/snapshot", "$/action/evaluate"]
    for event, expected in (("pull_request", [True, False]), ("workflow_run", [False, True])):
        assert [holds(step["if"], event) for step in STEPS[1:]] == expected


def test_the_snapshot_half_is_never_passed_a_key():
    step = STEPS[1]
    assert set(step) == {"if", "uses", "with"}  # no env either
    assert not re.search("key|token|secret", str(step["with"]), re.IGNORECASE)
    assert not re.search("key|token|secret", " ".join(SNAPSHOT), re.IGNORECASE)


def test_inputs_match_the_two_actions():
    assert set(TOP["inputs"]) == set(SNAPSHOT) | set(EVALUATE)
    assert {name for name in EVALUATE if re.search("key|token|secret", name)} == KEYS
    for step, half in zip(STEPS[1:], (SNAPSHOT, EVALUATE)):
        assert step["with"] == {name: "${{ inputs.%s }}" % name for name in half}
        for name, spec in half.items():
            for field in ("default", "required"):
                assert TOP["inputs"][name].get(field) == spec.get(field), name


def test_the_description_fits_the_marketplace_and_warns_about_two_files():
    assert len(TOP["description"]) < 125  # what action authors report its form accepts
    assert "two workflow files" in TOP["description"]


def test_the_readme_workflows_match_the_examples():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    section = readme.split("### From the GitHub Marketplace")[1].split("\n## ")[0]
    blocks = [yaml.safe_load(block) for block in re.findall(r"```yaml\n(.*?)```", section, re.S)]
    examples = [load(f"examples/workflows/{name}.yml") for name in ("toolshift", "toolshift-evaluate")]
    for example in examples:
        (job,) = example["jobs"].values()
        job["steps"][0]["uses"] = "asma-hachaichi/toolshift@VERSION"
    assert blocks == examples
