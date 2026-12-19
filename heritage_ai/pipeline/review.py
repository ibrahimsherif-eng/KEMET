"""CPU-only cross-split visual-similarity triage; never changes dataset assignments."""
import argparse
import heapq
import html
import json
from pathlib import Path

from PIL import Image, ImageOps


def difference_hash(path: Path) -> int:
    with Image.open(path) as source:
        image = ImageOps.exif_transpose(source).convert("L").resize(
            (9, 8), Image.Resampling.LANCZOS)
        pixels = image.load()
    value = 0
    for y in range(8):
        for x in range(8):
            value = (value << 1) | (pixels[x, y] > pixels[x + 1, y])
    return value


class HashIndex:
    """BK-tree using Hamming distance; equal hashes share a node."""

    def __init__(self):
        self.nodes = []

    def add(self, value: int, index: int):
        if not self.nodes:
            self.nodes.append((value, [index], {}))
            return
        cursor = 0
        while True:
            existing, indices, children = self.nodes[cursor]
            distance = (value ^ existing).bit_count()
            if distance == 0:
                indices.append(index)
                return
            if distance not in children:
                children[distance] = len(self.nodes)
                self.nodes.append((value, [index], {}))
                return
            cursor = children[distance]

    def query(self, value: int, radius: int):
        stack = [0] if self.nodes else []
        while stack:
            existing, indices, children = self.nodes[stack.pop()]
            distance = (value ^ existing).bit_count()
            if distance <= radius:
                for index in indices:
                    yield distance, index
            stack.extend(child for edge, child in children.items()
                         if distance - radius <= edge <= distance + radius)


def candidates(rows: list[dict], radius: int, limit: int):
    if not 0 <= radius <= 64 or limit < 1:
        raise ValueError("Radius must be 0..64 and limit must be positive")
    index = HashIndex()
    retained = []
    count = 0
    for right, row in enumerate(rows):
        value = int(row["dhash"], 16)
        for distance, left in index.query(value, radius):
            if rows[left]["split"] == row["split"]:
                continue
            count += 1
            # Keep the closest pairs, with stable input-order tie breaking.
            item = (-distance, -left, -right)
            if len(retained) < limit:
                heapq.heappush(retained, item)
            elif item > retained[0]:
                heapq.heapreplace(retained, item)
        index.add(value, right)
    pairs = [{"distance": -d, "left": -a, "right": -b}
             for d, a, b in sorted(retained, reverse=True)]
    return count, pairs


def review(dataset: Path, output: Path, radius: int = 4, limit: int = 100):
    if not 0 <= radius <= 64 or limit < 1:
        raise ValueError("Radius must be 0..64 and limit must be positive")
    dataset = dataset.resolve()
    output = output.resolve()
    if output == dataset or dataset in output.parents:
        raise ValueError("Review output must be outside the prepared dataset")
    if output.exists():
        raise ValueError("Review output already exists; choose a new directory")
    rows, failures = [], []
    for split in ("train", "valid", "test"):
        folder = dataset / split / "images"
        if not folder.is_dir():
            raise ValueError(f"Missing split directory: {folder}")
        for path in sorted(folder.iterdir()):
            if not path.is_file():
                continue
            relative = path.relative_to(dataset).as_posix()
            try:
                value = difference_hash(path)
                label = dataset / split / "labels" / f"{path.stem}.txt"
                classes = sorted({int(line.split()[0]) for line in
                                  label.read_text().splitlines() if line.strip()})
                rows.append({"file": relative, "split": split, "classes": classes,
                             "dhash": f"{value:016x}"})
            except (OSError, ValueError) as error:
                failures.append({"file": relative, "error": str(error)})
            if (len(rows) + len(failures)) % 4000 == 0:
                print(f"Hashed {len(rows)} images; {len(failures)} failures", flush=True)
    if not rows:
        raise ValueError("No readable images found")
    count, pairs = candidates(rows, radius, limit)
    output.mkdir(parents=True)
    report = {"method": "64-bit horizontal dHash, EXIF-oriented grayscale, LANCZOS 9x8",
              "radius": radius, "images_checked": len(rows), "failures": failures,
              "candidate_pairs": count, "retained_pairs": len(pairs), "limit": limit,
              "limitation": "Similarity candidates only, not confirmed duplicates or identities. "
              "May miss crops, viewpoint changes, and capture-session overlap.",
              "images": rows, "pairs": pairs}
    (output / "review.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    render_review(dataset, output, report)
    print(json.dumps({k: v for k, v in report.items() if k not in {"images", "pairs"}}),
          flush=True)
    return report


def render_review(dataset: Path, output: Path, report: dict):
    parts = ['<!doctype html><html lang="en"><meta charset="utf-8">',
             '<title>GEM cross-split review</title><style>',
             'body{font:16px sans-serif;max-width:1100px;margin:24px auto;padding:16px}',
             'section{border-top:1px solid #888;padding:16px}figure{display:inline-block;',
             'width:44%;vertical-align:top;margin:2%}img{max-width:100%}',
             'figcaption{overflow-wrap:anywhere}</style><h1>GEM cross-split review</h1>',
             f'<p>{html.escape(report["limitation"])}</p>',
             f'<p>Showing {len(report["pairs"])} of {report["candidate_pairs"]} candidates. '
             'Class numbers are dataset claims. No split or label was changed.</p>']
    for number, pair in enumerate(report["pairs"], 1):
        parts.append(f'<section><h2>Pair {number}: distance {pair["distance"]}/64</h2>')
        for side in ("left", "right"):
            row = report["images"][pair[side]]
            filename = f'{pair[side]}.jpg'
            target = output / filename
            if not target.exists():
                with Image.open(dataset / row["file"]) as source:
                    image = ImageOps.exif_transpose(source).convert("RGB")
                    image.thumbnail((420, 320))
                    image.save(target)
            caption = html.escape(f'{row["file"]} | classes {row["classes"]}')
            parts.append(f'<figure><img src="{filename}" alt="Dataset candidate">'
                         f'<figcaption>{caption}</figcaption></figure>')
        parts.append('</section>')
    parts.append('</html>')
    (output / "index.html").write_text("\n".join(parts), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("output", type=Path, help="New local/ directory for report and thumbnails")
    parser.add_argument("--radius", type=int, default=4)
    parser.add_argument("--limit", type=int, default=100)
    args = parser.parse_args()
    result = review(args.dataset, args.output, args.radius, args.limit)
    if result["failures"]:
        raise SystemExit(1)
