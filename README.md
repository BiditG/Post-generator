# MCQ Automated Post Generator

This workspace contains a generator that composes Instagram-style MCQ posts from a CSV and image template.

New tools added:

- `mcq_poster_cli.py` — a Click-based CLI to generate single-row or batch images.
- `streamlit_app.py` — a Streamlit UI to preview rows and download generated images.
- `requirements.txt` — Python dependencies for the CLI and Streamlit app.

Quick start

1. Create a virtual environment and install dependencies:

```powershell
# Windows PowerShell
python -m venv .venv; .\.venv\Scripts\Activate; pip install -r requirements.txt
```

2. CLI examples

Render row 2 from `train.converted.csv`:

```powershell
python mcq_poster_cli.py render-row --csv train.converted.csv --row 2 --template template.png --outdir posts_final5
```

Render all rows (batch):

```powershell
python mcq_poster_cli.py render-batch --csv train.converted.csv --template template.png --outdir posts_final5
```

Show info about a row:

```powershell
python mcq_poster_cli.py info --csv train.converted.csv --row 2
```

3. Streamlit

Run the interactive app to preview and download images:

```powershell
streamlit run streamlit_app.py
```

Notes
- The CLI and Streamlit app reuse `generate_posts.compose_image` and `generate_posts.read_csv` from this repo, so improvements to layout logic should be made in `generate_posts.py` and will be reflected in both tools.

If you'd like, I can:
- Add more options to the CLI (colors, spacing, badges)
- Add an asset manager in the Streamlit UI (upload icons, templates)
- Produce a small test suite to validate output filenames and simple image properties# Instagram MCQ Post Generator

This small tool fills a JPG/PNG template with MCQ questions from a CSV and produces ready-to-post images.

Quick start (PowerShell):

1. Install dependencies in your Python environment:

```powershell
python -m pip install -r requirements.txt
```

2. Run the generator with the sample CSV and let it create a default template:

```powershell
python generate_posts.py --csv sample_questions.csv --outdir output
```

3. To use your own template (e.g. `template.jpg`) and a custom font:

```powershell
python generate_posts.py --csv your_questions.csv --template template.jpg --font C:\Windows\Fonts\arial.ttf --outdir posts
```

CSV header expected: `id,question,option_a,option_b,option_c,option_d,answer(optional),caption(optional)`

Notes:
- If `--template` is not provided or the file isn't found, the script will generate a simple default 1080x1080 template.
- The script writes JPEG images into the `--outdir` directory.
