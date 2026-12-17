"""Артефакт етапу і запис у сховище."""

import io
import zipfile

import frontmatter
import pytest
import yaml

from tests.fixtures import APPROVE, COST_REVIEW, GOOD, GOOD_YAML, SEC
from workbench.exporters import (
    save_to_vault,
    slugify,
    to_vault_note,
    to_workflow_zip,
    workflow_file_name,
    workflow_path,
)


@pytest.mark.parametrize(
    "name, expected",
    [
        ("ci.yml", "ci.yml"),
        ("deploy-docs.yaml", "deploy-docs.yaml"),
        ("release", "release.yml"),
        ("../../etc/passwd", "passwd.yml"),
        (r"..\..\evil.yml", "evil.yml"),
        ("мій workflow.yml", "workflow.yml"),
        ("", "ci.yml"),
        (None, "ci.yml"),
    ],
)
def test_workflow_file_name_is_safe(name, expected):
    assert workflow_file_name(name) == expected
    assert workflow_path(name) == f".github/workflows/{expected}"


def test_zip_unpacks_into_github_workflows():
    data = to_workflow_zip(GOOD_YAML, "ci.yml")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert archive.namelist() == [".github/workflows/ci.yml"]
        assert archive.read(".github/workflows/ci.yml").decode() == GOOD_YAML
    assert yaml.safe_load(GOOD_YAML)["jobs"]["test"]["runs-on"] == "ubuntu-24.04"


def test_vault_note_has_metadata_yaml_and_links():
    state = {
        "draft": GOOD,
        "security_review": SEC,
        "cost_review": COST_REVIEW,
        "verdict": APPROVE,
        "drafts": 1,
    }
    reviewer = 'Іваненко "DevOps"'  # лапки не мають зламати frontmatter
    text = to_vault_note(
        run_id="abc123",
        reviewer=reviewer,
        request="CI для бібліотеки",
        yaml_text=GOOD_YAML,
        state=state,
        sources=["Semantic Versioning#Правила"],
        edited=True,
    )
    note = frontmatter.loads(text)
    assert note["approved_by"] == reviewer
    assert note["source"] == "workbench run abc123"
    assert "approved" in note["tags"]
    assert note.content.count("\n## ") >= 4
    assert "```yaml\n" + GOOD_YAML.rstrip() + "\n```" in note.content
    assert "- [[Semantic Versioning#Правила]]" in note.content
    assert "відредаговано людиною" in note.content


def test_save_to_vault_never_overwrites_and_stays_inside(tmp_path):
    first = save_to_vault(tmp_path, "one", "Workflow ci: CI/CD для main!")
    second = save_to_vault(tmp_path, "two", "Workflow ci: CI/CD для main!")
    assert first.parent == second.parent == tmp_path / "Inbox"
    assert first.name == "Workflow ci CICD для main.md"
    assert second.name == "Workflow ci CICD для main (2).md"
    assert first.read_text(encoding="utf-8") == "one"
    assert slugify("Workflow ci pytest на Python 3.12...") == "Workflow ci pytest на Python 3.12"
    assert slugify("../../.hidden") == "hidden"
    assert slugify("?!") == "workflow"
    for folder in ("../outside", ".", "/tmp"):
        with pytest.raises(ValueError):
            save_to_vault(tmp_path, "x", "x", folder=folder)
