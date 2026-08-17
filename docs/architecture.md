# Architecture

## Goal

Provide a fast, explainable, standalone proof-of-concept for alcohol label pre-screening without direct COLA integration.

## Flow

1. Reviewer enters application values or uploads a batch CSV.
2. Reviewer uploads one or more label images.
3. OpenCV performs lightweight image normalization.
4. Local Tesseract OCR extracts label text.
5. Deterministic validators compare application data with extracted text:
   - fuzzy matching for brand/class formatting differences,
   - numeric validation for ABV and proof,
   - normalized unit comparison for net contents,
   - strict/near-match handling for the Government Health Warning.
6. Ambiguous OCR or formatting cases are routed to `REVIEW`.
7. The app shows results and can export batch outcomes to CSV.

## Why local OCR rather than a cloud AI API?

Stakeholder notes emphasize:
- approximately five-second response time,
- constrained outbound network access,
- future privacy/security considerations,
- simple deployment and explainability.

Local OCR therefore minimizes network latency, external dependencies, and document-transfer concerns.

## Human-in-the-loop boundary

This prototype does not automatically approve COLA applications. It deliberately leaves these items for human review:
- warning heading boldness,
- physical type size,
- contrast and placement,
- complete beverage-specific regulatory requirements,
- ambiguous OCR,
- nuanced label interpretations.

## Deployment

Primary demonstration target: Streamlit Community Cloud.

The project also includes a Dockerfile to demonstrate portability to a controlled container environment.
