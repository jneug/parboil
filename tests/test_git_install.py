"""Exercise the Git subprocesses with local repositories, including paths with spaces."""

import json
import os
import subprocess

import pytest

from parboil.recipes import Repository


@pytest.fixture
def git_source(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")
    source = tmp_path / "source repo"
    source.mkdir()
    subprocess.run(["git", "init"], cwd=source, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=source, check=True)
    subprocess.run(
        ["git", "config", "user.email", "test@example.org"], cwd=source, check=True
    )
    return source


def write_recipe(path, text):
    (path / "template").mkdir(parents=True)
    (path / "parboil.json").write_text("{}")
    (path / "template" / "hello.txt").write_text(text)


def commit(source, message):
    subprocess.run(["git", "add", "."], cwd=source, check=True)
    subprocess.run(["git", "commit", "-m", message], cwd=source, check=True)


def test_git_install_and_update(git_source, tmp_path):
    write_recipe(git_source, "first")
    commit(git_source, "Create recipe")
    repo = Repository(tmp_path / "local recipes")

    (recipe,) = repo.install_from_github("hello", str(git_source))
    installed = recipe.root / "template" / "hello.txt"
    assert "hello" in repo
    assert installed.read_text() == "first"
    metadata = json.loads(recipe.meta_file.read_text())
    assert metadata["source_type"] == "github"
    assert metadata["source"] == str(git_source)

    (git_source / "template" / "hello.txt").write_text("second")
    commit(git_source, "Edit recipe")
    repo.update(recipe)
    assert installed.read_text() == "second"
    assert "updated" in json.loads(recipe.meta_file.read_text())


def test_git_install_collection(git_source, tmp_path):
    write_recipe(git_source / "one", "first")
    write_recipe(git_source / "two", "second")
    (git_source / "docs").mkdir()
    (git_source / "docs" / "readme.txt").write_text("Not a recipe")
    commit(git_source, "Create collection")
    repo = Repository(tmp_path / "local recipes")

    recipes = repo.install_from_github("collection", str(git_source), is_repo=True)
    assert set(repo) == {"one", "two"}
    assert {recipe.name for recipe in recipes} == {"one", "two"}
    for recipe in recipes:
        assert (recipe.root / "template" / "hello.txt").is_file()
        metadata = json.loads(recipe.meta_file.read_text())
        assert "source" not in metadata
        assert "source_type" not in metadata
