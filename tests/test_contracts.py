import json
import runpy

import jsonschema
import pytest
from pydantic import TypeAdapter, ValidationError

from backend.schemas.actions_gen import MuseumAction
from heritage_ai.common.config import ROOT


def test_generated_contracts_are_current():
    generated = runpy.run_path(str(ROOT / "contracts/action-schema/generate.py"))["generate"]()
    for path, content in generated.items():
        assert path.read_text(encoding="utf-8") == content


@pytest.mark.parametrize("action", [{"type": "rotate", "degrees": 900},
                                    {"type": "eval", "code": "alert(1)"},
                                    {"type": "return_to_idle", "extra": True}])
def test_schema_and_python_reject_unsafe_actions(action):
    schema = json.loads((ROOT / "contracts/action-schema/actions.schema.json").read_text())
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(action, schema)
    with pytest.raises(ValidationError):
        TypeAdapter(MuseumAction).validate_python(action)
