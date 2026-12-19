# GENERATED - DO NOT EDIT. Run make gen.
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ShowArtifact(BaseModel):
    model_config = ConfigDict(extra='forbid')
    type: Literal['show_artifact']
    artifact_id: str = Field(min_length=1)

class Rotate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    type: Literal['rotate']
    degrees: float = Field(ge=-360, le=360)

class ReturnToIdle(BaseModel):
    model_config = ConfigDict(extra='forbid')
    type: Literal['return_to_idle']

MuseumAction = ShowArtifact | Rotate | ReturnToIdle
