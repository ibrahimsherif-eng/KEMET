# KEMET · AI-Powered Museum Guide

![Python](https://img.shields.io/badge/Python-3.12%2B-306998) ![Backend](https://img.shields.io/badge/API-FastAPI-00796B) ![Client](https://img.shields.io/badge/React-TypeScript-245B86)

KEMET is an Arabic and English museum guide for exploring Egyptian heritage. A visitor can start with a question, a collection record or a photograph. The guide separates visual candidates from documented object identities and distinguishes collection evidence from generated explanations.

**Source edition.** Start the API and gallery without credentials. The catalog is empty by design. Museum records, class labels, photographs, model weights, voice files and the avatar are excluded. Recognition needs a compatible detector. The 3D voice view requires a separate GLB and can fail to load without it.

## First run

Use Python 3.12 or newer and a recent Node.js LTS with npm. The commands below use Windows PowerShell from the repository root.

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install --upgrade pip
.venv/Scripts/python.exe manage.py setup
.venv/Scripts/python.exe manage.py build
.venv/Scripts/python.exe manage.py start
```

On Linux or macOS use `.venv/bin/python` in place of `.venv/Scripts/python.exe`. Setup installs the Python development extras and runs `npm ci`. Start opens the built app on the first free loopback port from 8000 through 8002.

1. Switch between Arabic and English in the gallery. An empty collection is expected on first launch.
2. Open `/api/health` on the same origin. With no credentials or checkpoint, expect `chat: local` and `recognition: not_configured`.
3. Visit `/docs` for the API schema. `GET /api/artifacts` returns the current collection. `POST /api/recognize` accepts raw image bytes and returns HTTP 503 without a configured detector.

## Architecture

```mermaid
flowchart TD
  UI[React gallery and voice interface] <--> API[FastAPI]
  API --> CV[Image analysis and YOLO]
  API --> NLP[Bilingual retrieval and answers]
  API --> Speech[Speech recognition and synthesis]
  NLP --> Records[Local facts and registered sources]
  NLP -. optional .-> Provider[Gemini]
  API --> Actions[Schema-validated scene actions]
  Actions --> Scene[React Three Fiber scene]
```

| Directory | Responsibility |
| --- | --- |
| [heritage_ai](heritage_ai) | Python library for vision, NLP, retrieval and speech |
| [backend](backend) | HTTP endpoints, upload limits, guide orchestration and local settings |
| [frontend/src](frontend/src) | Gallery, study view, voice controls and Three.js scene |
| [knowledge](knowledge) | Empty catalog templates and validation entry point |
| [contracts/action-schema](contracts/action-schema) | JSON Schema and action type generator |
| [tests](tests) | Tests that can run independently of museum content |

### From a photograph to a candidate

```mermaid
flowchart LR
  A[Raw image] --> B[Size and decode checks]
  B --> C[Contrast and edges]
  C --> D[Enhanced preview]
  B --> E[YOLO on original image]
  C --> F[Reference comparison if informative]
  E --> G[Interpret evidence]
  F --> G
  G --> H[Annotated preview and bilingual explanation]
```

The [recognition pipeline](backend/recognition_pipeline.py) keeps enhancement separate from detector input. The default limits are 8 MiB and 24 million pixels. CPU inference checks the exact class names and order against the operator's catalog. A reference match alone cannot establish an identity.

### From a question to an answer

```mermaid
flowchart TD
  A[Typed question or transcript] --> B[Normalize and detect commands]
  B -->|Command| C[Local action]
  B -->|Question| D[Selected record and exact names]
  D --> E[TF-IDF or optional embedding ranking]
  E --> F[Retrieved context and recent conversation]
  F --> G[Local record answer]
  F -. optional .-> H[Gemini generation]
  G --> I[Response and available citations]
  H --> I
```

[Retrieval](heritage_ai/nlp/retrieval.py) keeps the selected record in context for follow-up questions. The retrieval-augmented generation path supplies candidate records to Gemini. Local answers can use registered facts without a provider key. Related records from an external collection are contextual references. Review generated answers before using them as curatorial text.

## Configure a private collection

Work in a **separate private checkout**. The four empty knowledge templates are tracked. Git will include edits to tracked files even when their names appear in `.gitignore`.

1. Supply an ordered list of permitted labels in `knowledge/catalog.yaml`. Map each exact label to Arabic in `knowledge/labels_ar.json`. Each label must produce a unique slug.
2. Register sources in `knowledge/sources.yaml` with title, publisher, URL and retrieval date. Use the [validated models](heritage_ai/rag/knowledge.py) for individual YAML files in `knowledge/artifacts/`. Each fact needs a topic, both languages and a registered source ID. Leave uncertain records empty.
3. Keep subject background in `knowledge/subjects.yaml` separate from object-specific facts. Run `python manage.py validate` in the activated environment, then rebuild the client after changing translations.

### Optional integrations

Set only the variables you need in the server environment or a private root `.env`. See [.env.example](.env.example). Leave unused settings unset. Install optional extras from the activated environment with, for example, `python -m pip install -e ".[cv]"`.

| Capability | Configuration |
| --- | --- |
| YOLO detection | `cv` extra and `HERITAGE_MODEL_PATH` pointing to a trusted detection checkpoint |
| Semantic ranking | `semantic` extra, `HERITAGE_EMBEDDING_MODEL_PATH` and `rag.semantic_retrieval: true` in [config.yaml](config.yaml) |
| Gemini | Server-only `KEMET_AI_API_KEY` and optional `GEMINI_TEXT_MODEL` |
| Local speech | `speech` extra, a faster-whisper directory in `HERITAGE_STT_MODEL_PATH` and Piper voices with adjacent JSON files via `HERITAGE_TTS_AR_PATH` and `HERITAGE_TTS_EN_PATH` |
| 3D guide | Supply your own authorized `frontend/public/models/kemet_final.glb` before building. See [the expected mesh and morph names](frontend/src/three/Priest.tsx). |

Keep the server on loopback. The local settings interface can write a key to disk. Never put a key in client code or a Vite variable. Gemini, online speech, external museum lookup and web fonts can involve network requests. Review provider settings and consent before processing visitor information.

## Verification and limitations

```bash
python manage.py test
python manage.py lint
python manage.py validate
python manage.py build
```

Run these commands inside the activated environment. Use `python manage.py gen` after editing the action schema. The source tests exercise code paths independent of the private collection. They do not establish recognition accuracy or historical accuracy.

The next evaluation should use permissioned visitor photos with known and out-of-catalog objects, separated from training data. Measure false matches and missed detections separately. Other priorities are testing the voice view without an avatar and expanding curator-reviewed bilingual records.

Ibrahim Sherif · Independent engineering project
