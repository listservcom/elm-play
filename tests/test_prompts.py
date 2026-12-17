import json

import pytest

from play import prompts
from play.settings import Settings


def make(tmp_path):
    """A prompts folder with a base variant and an add-on variant for extract."""
    prompts.create("extract", "base", "plain", "Graph it.", root=tmp_path)
    prompts.create("extract", "addon", "short", "Be short.", root=tmp_path)
    return tmp_path


def test_every_step_has_base_and_addon_by_default():
    assert prompts.sections_for("extract") == ("base", "addon")
    assert prompts.sections_for("transcribe") == ("base", "addon")


def test_base_then_the_one_addon(tmp_path):
    root = make(tmp_path)
    assert prompts.compose("extract", "plain", "short", root) == "Graph it.\n\nBe short.\n"


def test_no_addon_is_just_the_base(tmp_path):
    root = make(tmp_path)
    assert prompts.compose("extract", "plain", None, root) == "Graph it.\n"
    assert prompts.compose("extract", "plain", "", root) == "Graph it.\n"


def test_create_gives_an_id_and_a_file(tmp_path):
    root = make(tmp_path)
    vid = prompts.create("extract", "base", "receipts", "Read receipts.", "for shop bills", root)
    assert vid.startswith("v_")
    assert (root / "extract" / "base" / "receipts.md").read_text() == "Read receipts.\n"
    entry = prompts.index("extract", "base", root)[vid]
    assert entry["file"] == "receipts.md" and entry["notes"] == "for shop bills"
    assert entry["created_at"] == entry["updated_at"]


def test_names_are_unique_within_a_section_ignoring_case(tmp_path):
    root = make(tmp_path)
    with pytest.raises(FileExistsError, match="already a variant"):
        prompts.create("extract", "base", "PLAIN", "x", root=root)
    prompts.create("extract", "addon", "plain", "same name, other section", root=root)  # allowed


def test_a_variant_is_found_by_id_or_name(tmp_path):
    root = make(tmp_path)
    vid, entry = prompts.find("extract", "base", "plain", root)
    assert prompts.find("extract", "base", vid, root) == (vid, entry)
    assert prompts.read("extract", "base", vid, root) == "Graph it."


def test_rename_keeps_the_id_and_moves_the_file(tmp_path):
    root = make(tmp_path)
    vid, _ = prompts.find("extract", "base", "plain", root)
    prompts.update("extract", "base", vid, name="simple", root=root)
    assert not (root / "extract" / "base" / "plain.md").exists()
    assert (root / "extract" / "base" / "simple.md").read_text() == "Graph it.\n"
    assert prompts.find("extract", "base", vid, root)[0] == vid
    assert prompts.compose("extract", "simple", None, root) == "Graph it.\n"


def test_text_and_notes_changes_move_updated_at(tmp_path):
    root = make(tmp_path)
    vid, _ = prompts.find("extract", "base", "plain", root)
    prompts.update("extract", "base", vid, text="Graph it well.", root=root)
    assert prompts.read("extract", "base", vid, root) == "Graph it well."
    # a change that changes nothing keeps the time
    stamp = prompts.index("extract", "base", root)[vid]["updated_at"]
    prompts.update("extract", "base", vid, text="Graph it well.", notes="", root=root)
    assert prompts.index("extract", "base", root)[vid]["updated_at"] == stamp
    prompts.update("extract", "base", vid, notes="the stable base", root=root)
    assert prompts.index("extract", "base", root)[vid]["notes"] == "the stable base"


def test_a_rename_cannot_take_another_variants_name(tmp_path):
    root = make(tmp_path)
    prompts.create("extract", "base", "other", "x", root=root)
    with pytest.raises(FileExistsError):
        prompts.update("extract", "base", "plain", name="other", root=root)


def test_a_missing_addon_names_what_there_is(tmp_path):
    root = make(tmp_path)
    with pytest.raises(FileNotFoundError, match="there is: short"):
        prompts.compose("extract", "plain", "nope", root)


def test_check_finds_a_file_with_no_entry_and_an_entry_with_no_file(tmp_path):
    root = make(tmp_path)
    (root / "extract" / "base" / "loose.md").write_text("no entry\n")
    (root / "extract" / "addon" / "short.md").unlink()
    problems = prompts.check("extract", root)
    assert any("loose.md has no index entry" in p for p in problems)
    assert any("short" in p and "is missing" in p for p in problems)


def test_check_flags_a_folder_the_step_does_not_declare(tmp_path):
    root = make(tmp_path)
    prompts.create("extract", "doctype", "invoice", "x", root=root)
    problems = prompts.check("extract", root)
    assert any("doctype is a folder but not a section of extract" in p for p in problems)


def test_migrate_renames_addons_indexes_folders_and_archives_versions(tmp_path):
    (tmp_path / "extract" / "base").mkdir(parents=True)
    (tmp_path / "extract" / "base" / "plain.md").write_text("Graph it.\n")
    (tmp_path / "extract" / "addons").mkdir()
    (tmp_path / "extract" / "addons" / "short.md").write_text("Be short.\n")
    (tmp_path / "extract" / "versions" / "base" / "v1").mkdir(parents=True)
    (tmp_path / "extract" / "versions" / "base" / "v1" / "plain.md").write_text("Old.\n")
    prompts.migrate(tmp_path)
    assert prompts.compose("extract", "plain", "short", tmp_path) == "Graph it.\n\nBe short.\n"
    assert not (tmp_path / "extract" / "addons").exists()
    assert (tmp_path / "extract" / "_archive" / "versions" / "base" / "v1" / "plain.md").exists()
    assert not (tmp_path / "extract" / "versions").exists()
    assert prompts.folders("extract", tmp_path) == ["addon", "base"]
    assert prompts.check("extract", tmp_path) == []
    assert prompts.migrate(tmp_path) == []  # a second run changes nothing


def test_a_run_records_the_ids_and_names_it_used(tmp_path):
    root = make(tmp_path)
    used = prompts.used("extract", "plain", "short", root)
    assert used["base"]["name"] == "plain" and used["base"]["id"].startswith("v_")
    assert used["addon"] == {
        "id": prompts.find("extract", "addon", "short", root)[0],
        "name": "short",
    }
    assert prompts.used("extract", "plain", None, root)["addon"] is None


def test_record_gives_the_used_ids_and_marks_a_missing_name_as_none(tmp_path):
    root = make(tmp_path)
    ok = prompts.record(Settings(extract={"base": "plain", "addon": "short"}), root)
    assert ok["extract"]["base"]["name"] == "plain"
    assert ok["extract"]["addon"]["name"] == "short"
    gone = prompts.record(Settings(extract={"base": "gone", "addon": None}), root)
    assert gone["extract"] is None
    assert json.dumps(ok)  # plain data, ready for summary.json


def test_remove_moves_the_file_aside_and_unindexes_it(tmp_path):
    prompts.create("extract", "addon", "keep", "some text", root=tmp_path)
    prompts.remove("extract", "addon", "keep", root=tmp_path)
    assert prompts.variants("extract", "addon", tmp_path) == []
    moved = list((tmp_path / "extract" / "addon" / "_archive").glob("v_*-keep.md"))
    assert len(moved) == 1 and moved[0].read_text() == "some text\n"
    assert prompts.check("extract", tmp_path) == []
