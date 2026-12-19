import random

import pytest
from PIL import Image

from heritage_ai.pipeline.review import HashIndex, candidates, review


def test_index_matches_brute_force():
    rng = random.Random(42)
    values = [rng.getrandbits(64) for _ in range(80)]
    values += [values[0], values[0] ^ 3, values[1] ^ 15]
    index = HashIndex()
    for number, value in enumerate(values):
        index.add(value, number)
    for radius in (0, 4, 32, 64):
        for value in values[:5]:
            expected = sorted(((value ^ other).bit_count(), number)
                              for number, other in enumerate(values)
                              if (value ^ other).bit_count() <= radius)
            assert sorted(index.query(value, radius)) == expected


def test_candidates_count_all_but_bound_report():
    rows = [{"dhash": "0", "split": split} for split in ("train", "train", "valid", "test")]
    count, pairs = candidates(rows, radius=0, limit=2)
    assert count == 5
    assert pairs == [{"distance": 0, "left": 0, "right": 2},
                     {"distance": 0, "left": 0, "right": 3}]


def test_review_outputs_and_preserves_data(tmp_path):
    dataset = tmp_path / "dataset"
    for split in ("train", "valid", "test"):
        folder = dataset / split
        (folder / "images").mkdir(parents=True)
        (folder / "labels").mkdir()
        Image.new("RGB", (16, 16), "red").save(folder / "images/a.png")
        (folder / "labels/a.txt").write_text("0 .5 .5 .5 .5\n")
    before = {p: p.read_bytes() for p in dataset.rglob("*") if p.is_file()}
    output = tmp_path / "review"
    report = review(dataset, output)
    assert report["images_checked"] == 3
    assert report["candidate_pairs"] == 3
    assert not report["failures"]
    assert (output / "index.html").is_file()
    assert before == {p: p.read_bytes() for p in dataset.rglob("*") if p.is_file()}
    with pytest.raises(ValueError, match="already exists"):
        review(dataset, output)
    with pytest.raises(ValueError, match="outside"):
        review(dataset, dataset / "review")
