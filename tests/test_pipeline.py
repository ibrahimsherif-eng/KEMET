from zipfile import ZipFile

import pytest

from heritage_ai.pipeline.audit import inspect_zip, safe_members, validate_label
from heritage_ai.pipeline.prepare import grouped_splits


@pytest.mark.parametrize("line", ["51 .5 .5 .1 .1", "0 nan .5 .1 .1", "0 0 .5 .5 .5",
                                  "0 .5 .5 0 .2", "0.5 .5 .5 .1 .1", "0 .5 .5"])
def test_invalid_boxes_rejected(line):
    with pytest.raises(ValueError):
        validate_label(line, 51)


def test_valid_and_background_labels():
    assert validate_label("0 .5 .5 1 1\n1 .2 .3 .1 .2", 2) == [0, 1]
    assert validate_label("", 2) == []


def test_transitive_grouping_and_determinism():
    rows = [{"image": "a", "sha256": "1", "origin": "photo1"},
            {"image": "b", "sha256": "2", "origin": "photo1"},
            {"image": "c", "sha256": "2", "origin": "photo2"}]
    assignment = grouped_splits(rows)
    assert len(set(assignment.values())) == 1
    assert assignment == grouped_splits(list(reversed(rows)))


def test_archive_traversal_rejected(tmp_path):
    path = tmp_path / "unsafe.zip"
    with ZipFile(path, "w") as archive:
        archive.writestr("../escape.txt", "bad")
    with ZipFile(path) as archive, pytest.raises(ValueError, match="Unsafe"):
        list(safe_members(archive))


def test_audit_finds_cross_split_duplicates(tmp_path):
    path = tmp_path / "sample.zip"
    with ZipFile(path, "w") as archive:
        archive.writestr("data.yaml", "names: [Statue]\nnc: 1\n")
        for split in ("train", "test"):
            archive.writestr(f"{split}/images/sample.rf.{split}.jpg", b"same-image-bytes")
            archive.writestr(f"{split}/labels/sample.rf.{split}.txt", "0 .5 .5 .2 .2")
    report, _ = inspect_zip(path)
    assert report["cross_split_exact_duplicate_groups"] == 1
    assert report["cross_split_filename_groups"] == 1
