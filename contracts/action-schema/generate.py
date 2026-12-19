"""Generate both languages from the deliberately small action-schema vocabulary."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def generate() -> dict[Path, str]:
    schema = json.loads((Path(__file__).parent / "actions.schema.json").read_text())
    py = ["# GENERATED - DO NOT EDIT. Run make gen.",
          "from typing import Literal", "", "from pydantic import BaseModel, ConfigDict, Field",
          "", ""]
    ts = ["// GENERATED - DO NOT EDIT. Run make gen."]
    names = []
    for variant in schema["oneOf"]:
        name = variant["title"]
        names.append(name)
        py += [f"class {name}(BaseModel):", "    model_config = ConfigDict(extra='forbid')"]
        fields = []
        for key, prop in variant["properties"].items():
            if key not in variant["required"]:
                raise ValueError("Optional fields are not supported by this generator")
            if "const" in prop:
                ptype, ttype = f"Literal[{prop['const']!r}]", json.dumps(prop["const"])
            else:
                types = {"string": ("str", "string"), "number": ("float", "number")}
                ptype, ttype = types[prop["type"]]
            limits = {"ge": prop.get("minimum"), "le": prop.get("maximum"),
                      "min_length": prop.get("minLength")}
            constraints = ", ".join(f"{k}={v}" for k, v in limits.items() if v is not None)
            py.append(f"    {key}: {ptype}" + (f" = Field({constraints})" if constraints else ""))
            fields.append(f"{key}: {ttype}")
        py.append("")
        ts.append(f"export type {name} = {{ {'; '.join(fields)} }};")
    py.append("MuseumAction = " + " | ".join(names))
    ts.append("export type MuseumAction = " + " | ".join(names) + ";")
    return {ROOT / "backend/schemas/actions_gen.py": "\n".join(py) + "\n",
            ROOT / "frontend/src/three/actions_gen.ts": "\n".join(ts) + "\n"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for path, content in generate().items():
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                raise SystemExit(f"Generated file is stale: {path}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
