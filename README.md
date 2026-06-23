# 3D Product Viewer from Photos

A Django web application that converts a single product photo into an
interactive 3D model (`.glb`/`.obj`) that users can rotate and zoom in
the browser. Built specifically to run on **Windows, CPU-only (no NVIDIA GPU),
without Node.js**.

---

## 1. How it works (Architecture)

```
 Browser (HTML + <model-viewer> via CDN, plain JS, no Node build step)
        │  uploads photo (AJAX POST)
        ▼
 Django View (viewer3d/views.py)
        │  saves image -> media/uploads/
        │  enqueues background job (threading.Thread, no Celery required)
        ▼
 AI Engine (ai_engine/reconstruct.py)
        │  1. rembg  -> removes background, isolates product
        │  2. TripoSR (CPU mode) -> single image -> 3D mesh
        │  3. trimesh -> exports .glb
        ▼
 Result saved -> media/models/<job_id>.glb
        │
        ▼
 Frontend polls job status -> when done, loads .glb into
 <model-viewer> web component (CDN script, fully offline-capable after
 first load if you self-host the JS file)
```

### Why these choices
- **TripoSR**: state-of-the-art *single-image-to-3D* model that runs in
  under a minute on CPU for low-poly product previews. No GPU needed
  (just slower — ~30-90s per image on a modern CPU).
- **rembg**: cleans the product photo (removes background) before
  reconstruction — massively improves mesh quality.
- **<model-viewer>**: Google's web component, loaded via CDN `<script>`
  tag — zero Node.js / npm / webpack needed.
- **threading instead of Celery**: keeps setup simple for a portfolio
  project. Celery+Redis config is included as commented-out code for
  when you want to scale.

---

## 2. Project Structure

```
3d_product_viewer/
├── manage.py
├── requirements.txt
├── config/                 # Django project settings
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── viewer3d/                # Main app
│   ├── models.py            # ProductModel (job tracking)
│   ├── views.py              # Upload, status, result views
│   ├── urls.py
│   ├── serializers.py
│   ├── tasks.py              # Background reconstruction runner
│   ├── templates/viewer3d/
│   │   └── index.html        # Upload + viewer UI
│   └── static/
│       ├── css/style.css
│       └── js/main.js
├── ai_engine/
│   ├── __init__.py
│   ├── background_removal.py # rembg wrapper
│   ├── reconstruct.py        # TripoSR pipeline wrapper
│   └── model_cache/          # downloaded TripoSR weights (auto)
├── core/
│   └── rag_describer.py      # Optional: LangChain+Chroma product description
└── media/
    ├── uploads/               # user photos
    └── models/                # generated .glb files
```

---

## 3. Setup (Windows, CPU-only)

```powershell
# 1. Create virtual environment
python -m venv venv
venv\Scripts\activate

# 2. Install PyTorch CPU build first (important - avoids CUDA downloads)
pip install torch==2.2.1 torchvision==0.17.1 --index-url https://download.pytorch.org/whl/cpu

# 3. Install remaining requirements
pip install -r requirements.txt

# 4. Run migrations
python manage.py migrate

# 5. (First run only) Pre-download TripoSR weights
python manage.py download_models

# 6. Start server
python manage.py runserver
```

Visit `http://127.0.0.1:8000/`.

---

## 4. Usage

1. Upload a clear photo of a product (white/plain background works best,
   rembg handles cleanup of busier backgrounds too).
2. Click "Generate 3D Model".
3. Wait ~30-90 seconds (CPU). A progress indicator polls `/status/<id>/`.
4. When ready, the `.glb` model loads automatically in the embedded
   `<model-viewer>` — drag to rotate, scroll/pinch to zoom.
5. Download the `.glb` or `.obj` file via the "Download" button.

---

## 5. Notes on CPU performance

- TripoSR default resolution can be reduced (`mc_resolution` parameter
  in `ai_engine/reconstruct.py`, default lowered to 128 instead of 256)
  for faster CPU inference at slightly lower mesh detail.
- First request after server start is slow (model loading into memory).
  The model is cached in a module-level singleton so subsequent requests
  are faster.
- For multiple concurrent users, consider a proper task queue
  (Celery + Redis, config stubs included) instead of raw threads.

---

## 6. Optional: RAG Product Description Module

`core/rag_describer.py` demonstrates a small LangChain + ChromaDB +
SentenceTransformers pipeline that generates a marketing description
for the product based on similar items in a local knowledge base. This
is optional and not wired into the main upload flow by default — see
the file's docstring for how to enable it.
