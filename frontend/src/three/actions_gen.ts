// GENERATED - DO NOT EDIT. Run make gen.
export type ShowArtifact = { type: "show_artifact"; artifact_id: string };
export type Rotate = { type: "rotate"; degrees: number };
export type ReturnToIdle = { type: "return_to_idle" };
export type MuseumAction = ShowArtifact | Rotate | ReturnToIdle;
