# TTB LabelVerify AI

A standalone proof-of-concept for AI-assisted alcohol label pre-screening.

The prototype uses local machine-learning-based OCR (Tesseract), lightweight image processing, fuzzy matching, and deterministic validation rules to compare information in an alcohol label image with application data.

## Why this design

The stakeholder notes point to four important constraints:

1. **Speed:** results should return in roughly five seconds for a normal label.
2. **Ease of use:** the interface should be understandable to reviewers with different levels of technical comfort.
3. **Batch support:** reviewers may receive hundreds of label applications at once.
4. **Limited outbound connectivity:** runtime dependence on external ML endpoints could fail in a restricted government network.

For those reasons, the prototype performs OCR locally and does not require an external AI API during normal use.

## Core capabilities

- Upload a label image and application values
- OCR label text locally with Tesseract
- Validate:
  - brand name
  - class/type
  - alcohol by volume
  - optional proof consistency
  - net contents
  - Government Health Warning text/capitalization
- Human-tolerant brand/class matching for differences such as:
  - `STONE'S THROW`
  - `Stone's Throw`
- `PASS`, `REVIEW`, and `FAIL` outcomes
- OCR confidence and processing-time display
- Batch CSV + multi-image upload
- Downloadable batch results
- Clear error handling
- No database or document retention
- No outbound AI inference API at runtime

## Important prototype boundary

This is a **decision-support / pre-screening prototype**, not an automated COLA approval system.

Image OCR alone is not a reliable way to certify every visual-formatting requirement. The prototype therefore leaves warning-heading boldness, physical type size, contrast, placement, and complete beverage-specific regulatory review to a human compliance agent.

TTB's current public guidance states that the prescribed Government Health Warning must appear on applicable alcohol beverage labels, and that `GOVERNMENT WARNING` must be in capital letters and bold type. The prototype automates wording/capitalization checks and clearly identifies the remaining visual checks as manual review items.

Official references:
- https://www.ttb.gov/regulated-commodities/beverage-alcohol/distilled-spirits/ds-labeling-home/ds-health-warning
- https://www.ttb.gov/regulated-commodities/beverage-alcohol/distilled-spirits/ds-labeling-home/anatomy-of-a-distilled-spirits-label-tool
- https://www.ecfr.gov/current/title-27/chapter-I/subchapter-A/part-16

## Repository structure

```text
ttb-labelverify-ai/
├── app.py
├── requirements.txt
├── packages.txt
├── Dockerfile
├── README.md
├── src/
│   ├── __init__.py
│   ├── image_processing.py
│   ├── matching.py
│   ├── models.py
│   ├── ocr.py
│   └── validators.py
├── tests/
│   └── test_validators.py
├── samples/
│   ├── sample_applications.csv
│   └── sample_label.png
└── docs/
    └── architecture.md
```

## Local setup

### Prerequisites

- Python 3.11+
- Tesseract OCR

### Windows

Install Tesseract OCR and ensure `tesseract.exe` is available on your system `PATH`.

Then:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

### macOS

```bash
brew install tesseract
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

### Ubuntu/Debian

```bash
sudo apt-get update
sudo apt-get install -y tesseract-ocr
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Run tests

```bash
pytest -q
```

## Streamlit Community Cloud deployment

1. Push this repository to GitHub.
2. Create a new Streamlit Community Cloud app.
3. Select this repository and the `main` branch.
4. Set the main file path to `app.py`.
5. Deploy.

`requirements.txt` contains Python dependencies.  
`packages.txt` requests the system package `tesseract-ocr`.

No API key or secret is required.

## Batch CSV format

Required columns:

```csv
image_filename,brand_name,class_type,abv,net_contents
sample_label.png,OLD TOM DISTILLERY,Kentucky Straight Bourbon Whiskey,45,750 mL
```

The uploaded image filename must match `image_filename`.

## Assumptions

- Prototype input contains no sensitive data.
- Label artwork is supplied as PNG/JPG/JPEG.
- Common fields are the focus of the proof-of-concept.
- OCR may introduce character or punctuation errors.
- Fuzzy matching is appropriate for human-tolerant brand/class comparisons but is **not** used to silently approve a materially different Government Health Warning.
- Ambiguous results are routed to human review rather than forced into a pass/fail answer.

## Trade-offs and limitations

- Perspective correction for severely angled bottle photography is not implemented.
- Glare and very low-resolution images can reduce OCR accuracy.
- Warning boldness and physical type-size compliance are not automatically certified.
- The prototype does not integrate with COLA or retain uploaded documents.
- Beverage-specific mandatory-label requirements beyond the common fields are not fully automated.
- Batch processing is sequential to keep the prototype simple and predictable; production architecture could parallelize workers.

## Security and privacy notes

- No external AI/ML API calls at runtime.
- No database.
- Uploaded files are processed in memory during the active Streamlit session.
- No credentials are stored in the repository.
- A production federal deployment would require the appropriate security, privacy, retention, accessibility, authorization, and infrastructure reviews.

## Future improvements

- Perspective correction and glare handling
- Bounding-box highlighting for each detected field
- Better visual font-weight/type-size analysis
- Beverage-specific rule sets
- Parallel batch workers
- Accessibility review
- Integration with an authorized internal workflow/API
