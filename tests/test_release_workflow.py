import os
import subprocess
import textwrap
from pathlib import Path

import pytest

WORKFLOW = Path(__file__).resolve().parents[1] / ".github/workflows/release-assets.yml"
COMMIT = "a" * 40


def workflow_script(step_name):
    content = WORKFLOW.read_text(encoding="utf-8")
    step = content.split(f"      - name: {step_name}\n", 1)[1]
    script = step.split("        run: |\n", 1)[1].split("\n      - name:", 1)[0]
    script = script.split("\n  build:", 1)[0]
    return textwrap.dedent(script)


@pytest.fixture
def workflow_env(tmp_path):
    gh = tmp_path / "gh"
    gh.write_text(
        textwrap.dedent(
            """\
            #!/usr/bin/env python3
            import json
            import os
            import sys
            from pathlib import Path

            args = sys.argv[1:]
            endpoint = next((arg for arg in args if arg.startswith("repos/")), "")
            created = Path(os.environ["RUNNER_TEMP"]) / "created"
            if endpoint.endswith("/releases/42"):
                print(json.dumps({
                    "draft": True,
                    "tag_name": os.environ["RELEASE_TAG"],
                    "target_commitish": "feature",
                    "prerelease": os.environ.get("DRAFT_PRERELEASE", "true") == "true",
                }))
            elif endpoint.endswith("/git/refs") and "POST" in args:
                created.touch()
                print("{}")
            elif "/git/ref/tags/" in endpoint:
                if created.exists() or os.environ.get("TAG_EXISTS") == "true":
                    print("{}")
                else:
                    print("gh: Not Found (HTTP 404)", file=sys.stderr)
                    sys.exit(1)
            elif "/commits/" in endpoint:
                if "refs%2Ftags%2F" in endpoint:
                    print(os.environ.get("TAG_SHA", os.environ["COMMIT_SHA"]))
                else:
                    print(os.environ.get("TARGET_SHA", os.environ["COMMIT_SHA"]))
            else:
                print(f"Unexpected gh call: {args}", file=sys.stderr)
                sys.exit(1)
            """
        ),
        encoding="utf-8",
    )
    gh.chmod(0o755)
    return {
        **os.environ,
        "PATH": f"{tmp_path}:{os.environ['PATH']}",
        "RUNNER_TEMP": str(tmp_path),
        "GITHUB_OUTPUT": str(tmp_path / "outputs"),
        "GITHUB_REPOSITORY": "example/project",
        "DEFAULT_BRANCH": "main",
        "WORKFLOW_SHA": COMMIT,
        "COMMIT_SHA": COMMIT,
        "RELEASE_ID": "42",
        "EXPECTED_PRERELEASE": "true",
    }


@pytest.mark.parametrize(
    ("ref", "tag", "expected_prerelease"),
    [
        ("refs/heads/main", "v1.2.3", "false"),
        ("refs/heads/main", "v1.2.3rc1", "true"),
        ("refs/heads/main", "v1.2.3a1", "true"),
        ("refs/heads/main", "v1.2.3b1", "true"),
        ("refs/heads/feature", "v1.2.3a1", "true"),
        ("refs/heads/feature", "v1.2.3b1", "true"),
    ],
)
def test_release_input_accepts_branch_specific_tags(
    workflow_env, ref, tag, expected_prerelease
):
    result = subprocess.run(
        [
            "bash",
            "-eo",
            "pipefail",
            "-c",
            workflow_script("Validate tag and selected branch"),
        ],
        env={**workflow_env, "GITHUB_REF": ref, "RELEASE_TAG": tag},
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    outputs = (
        Path(workflow_env["GITHUB_OUTPUT"]).read_text(encoding="utf-8").splitlines()
    )
    assert outputs == [
        f"tag={tag}",
        f"package_version={tag.removeprefix('v')}",
        f"prerelease={expected_prerelease}",
    ]


@pytest.mark.parametrize(
    ("ref", "tag"),
    [
        ("refs/heads/main", "1.2.3a1"),
        ("refs/heads/feature", "1.2.3a1"),
        ("refs/heads/feature", "1.2.3"),
        ("refs/heads/feature", "v1.2.3"),
        ("refs/heads/feature", "v1.2.3rc1"),
        ("refs/tags/v1.2.3", "v1.2.3"),
    ],
)
def test_release_input_rejects_wrong_branch_or_tag(workflow_env, ref, tag):
    result = subprocess.run(
        [
            "bash",
            "-eo",
            "pipefail",
            "-c",
            workflow_script("Validate tag and selected branch"),
        ],
        env={**workflow_env, "GITHUB_REF": ref, "RELEASE_TAG": tag},
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode != 0
    assert result.stderr


def test_release_input_rejects_existing_tag_on_another_commit(workflow_env):
    result = subprocess.run(
        [
            "bash",
            "-eo",
            "pipefail",
            "-c",
            workflow_script("Validate tag and selected branch"),
        ],
        env={
            **workflow_env,
            "GITHUB_REF": "refs/heads/feature",
            "RELEASE_TAG": "v1.2.3a1",
            "TAG_EXISTS": "true",
            "TAG_SHA": "b" * 40,
        },
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode != 0
    assert "already exists" in result.stderr


@pytest.mark.parametrize("target_matches", [True, False])
def test_tag_creation_requires_matching_draft_target(workflow_env, target_matches):
    result = subprocess.run(
        [
            "bash",
            "-eo",
            "pipefail",
            "-c",
            workflow_script("Create or verify the release tag at the selected commit"),
        ],
        env={
            **workflow_env,
            "RELEASE_TAG": "v1.2.3a1",
            "TARGET_SHA": COMMIT if target_matches else "b" * 40,
        },
        text=True,
        capture_output=True,
        check=False,
    )
    assert (result.returncode == 0) == target_matches, result.stderr
    assert (Path(workflow_env["RUNNER_TEMP"]) / "created").exists() == target_matches
    if not target_matches:
        assert "does not point to the selected commit" in result.stderr


@pytest.mark.parametrize("tag_matches", [True, False])
def test_existing_tag_must_point_to_selected_commit(workflow_env, tag_matches):
    result = subprocess.run(
        [
            "bash",
            "-eo",
            "pipefail",
            "-c",
            workflow_script("Create or verify the release tag at the selected commit"),
        ],
        env={
            **workflow_env,
            "RELEASE_TAG": "v1.2.3a1",
            "TAG_EXISTS": "true",
            "TAG_SHA": COMMIT if tag_matches else "b" * 40,
            "TARGET_SHA": "b" * 40,
        },
        text=True,
        capture_output=True,
        check=False,
    )
    assert (result.returncode == 0) == tag_matches, result.stderr
    assert not (Path(workflow_env["RUNNER_TEMP"]) / "created").exists()
    if not tag_matches:
        assert "not the selected commit" in result.stderr


def test_tag_is_not_created_if_prerelease_flag_changed(workflow_env):
    result = subprocess.run(
        [
            "bash",
            "-eo",
            "pipefail",
            "-c",
            workflow_script("Create or verify the release tag at the selected commit"),
        ],
        env={**workflow_env, "RELEASE_TAG": "v1.2.3a1", "DRAFT_PRERELEASE": "false"},
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode != 0
    assert "prerelease flag changed" in result.stderr
    assert not (Path(workflow_env["RUNNER_TEMP"]) / "created").exists()
