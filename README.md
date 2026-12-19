# KEMET · AI-Powered Museum Guide

KEMET helps visitors explore Egyptian heritage in Arabic and English. Start with a photograph, a collection record or a spoken question. The guide keeps visual matches separate from verified identities and shows when an explanation draws on registered sources.

[Interface tour](#interface-tour) · [First run](#first-run) · [Architecture](#architecture) · [Reading recognition results](#reading-recognition-results) · [Detector evaluation](#detector-evaluation) · [Configure a private collection](#configure-a-private-collection) · [Verification and limitations](#verification-and-limitations)

**Public source edition.** Start the API and gallery without credentials. The catalog is empty by design. Museum records, class labels, photographs, model weights, voice files and the avatar are excluded. Recognition needs a compatible detector. The 3D voice view requires a separate GLB and can fail to load without it.

## Interface tour

![English KEMET desktop gallery showing the empty public collection and navigation controls](docs/assets/gallery.png)

*The English gallery in the public build. Zero records is the expected result before an operator supplies a collection.*

### Identify an object

![Camera and image upload controls in the desktop study view](docs/assets/identify.png)

*Open `/#study` and choose **Identify an artifact**. The interface accepts a photograph, but returning candidates requires a compatible detector and catalog.*

<details>
<summary>Arabic mobile layout</summary>

<img src="docs/assets/arabic.png" width="300" alt="Arabic gallery showing right-to-left navigation, search, categories and sorting">

The gallery changes its reading direction along with the language. Try `/?lang=ar` on the running server.

</details>

### Bilingual commands

These responses came from `POST /api/chat` in a local installation with a selected record. The local command handler answered both requests in each language. No collection text is reproduced.

| Input | Guide response |
| --- | --- |
| `hello` | Welcome. I'm Kemet, your virtual guide. Ask about this artifact, or say next. |
| `مرحبا` | أهلًا بيك. أنا كيمت، مرشدك الافتراضي. اسألني عن القطعة اللي قدامك، أو قول التالي. |
| `help` | Say explain this artifact, what is it made of, next, repeat, or stop. To identify a photo, say open camera. |
| `مساعدة` | قول اشرح القطعة، أو مصنوعة من إيه، أو التالي، أو كرر، أو وقف المحادثة. وللتعرف على صورة قول افتح الكاميرا. |

[Command matching](heritage_ai/nlp/intents.py) compares normalized tokens against complete phrases. A longer question containing the word “next” can therefore continue through retrieval.

### A visit from start to finish

```mermaid
sequenceDiagram
    participant V as Visitor
    participant UI as Gallery
    participant API as FastAPI
    participant CV as Recognizer
    participant G as Guide
    V->>UI: Choose a photo
    UI->>API: POST /api/recognize
    API->>CV: Decode and analyze
    CV-->>API: Ranked evidence
    API-->>UI: Candidate list
    V->>UI: Choose a candidate and ask a question
    UI->>API: POST /api/chat
    API->>G: Record, evidence and recent turns
    G-->>API: Reply and available citations
    API-->>UI: Answer and scene actions
    UI-->>V: Display response
```

*This path assumes a configured collection and detector. A visitor can also start from the gallery and skip recognition.*

## First run

Use Python 3.12 or newer and a recent Node.js LTS with npm. You can try the gallery and inspect the API without creating an environment file. The commands below use Windows PowerShell from the repository root.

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

### Image processing · From a photograph to a candidate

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

### NLP and RAG · From a question to an answer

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

## Reading recognition results

A previous local integration check returned the corresponding class for three training reference photos. A blank white control produced no identification. These examples demonstrate behavior on familiar inputs and a simple control. They cannot measure generalization. The photographs and labels are withheld.

| Current API outcome | Interpretation |
| --- | --- |
| `model_candidates` | The detector returned a region for a known label. The strongest detection per class is retained, up to five classes. |
| `visual_references` | No accepted detector candidate, but local image comparison returned similar references. |
| `insufficient_evidence` | Neither source yielded a candidate. Near-featureless inputs bypass reference matching. |
| HTTP 503 | The recognizer is unavailable. Check the server configuration before interpreting the image. |

With your own authorized image, submit the binary body directly. Change the port if the launcher selected another one.

```bash
curl --data-binary @photo.jpg -H "Content-Type: image/jpeg" http://127.0.0.1:8000/api/recognize
```

The [interpretation layer](heritage_ai/cv/interpretation.py) separates scores from identity. The configured confidence threshold of 0.65 filters detections. It has not been calibrated for rejecting unfamiliar objects.

## Detector evaluation

**Preliminary dataset results.** A prior cloud run trained YOLO11n for 50 epochs at image size 640, batch size 8 and seed 42. The chart uses every epoch of the saved results CSV. The test row comes from the separate evaluation JSON. The public source omits the run files and checkpoint.

![Training and validation box loss fall over 50 epochs while validation mAP50–95 ends at 0.9418](docs/assets/training.svg)

*Horizontal axes show epoch number. Lower box loss indicates better localization during optimization. Higher mAP50–95 indicates better detection performance across overlap thresholds.*

| Split | Precision | Recall | mAP50 | mAP50–95 |
| --- | ---: | ---: | ---: | ---: |
| Validation, epoch 50 | 0.99873 | 1.00000 | 1.00000 | 0.94180 |
| Test | 0.99842 | 1.00000 | 1.00000 | 0.94632 |

Visually near-identical photographs remain across splits despite duplicate grouping. This can inflate all four metrics. A perfect recorded recall on these images does not establish perfect visitor recognition. No independent visitor-photo accuracy or unknown-object rejection rate is available.

The [preparation code](heritage_ai/pipeline/prepare.py) handles grouping. A stronger follow-up would hold out complete capture sessions, separate known and unknown objects, and report false matches alongside missed detections.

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

A future evaluation should use permissioned visitor photos with known and out-of-catalog objects, separated from training data. Measure false matches and missed detections separately. Other priorities are testing the voice view without an avatar and expanding curator-reviewed bilingual records.

Ibrahim Sherif · Independent engineering project
