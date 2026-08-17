\
from __future__ import annotations

import io
import time

import pandas as pd
import streamlit as st
from PIL import Image

from src.image_processing import preprocess_image
from src.ocr import run_ocr
from src.validators import overall_status, verify_label


st.set_page_config(
    page_title="TTB LabelVerify AI",
    page_icon="✓",
    layout="wide",
)

st.title("TTB LabelVerify AI")
st.caption(
    "Standalone proof-of-concept for AI-assisted alcohol label pre-screening. "
    "Local OCR + deterministic validation; no runtime external AI API calls."
)

with st.expander("Prototype scope and reviewer note", expanded=False):
    st.write(
        "This tool is decision support, not an automated COLA approval system. "
        "It compares common application fields with OCR-extracted label text and "
        "routes ambiguous cases to human review. Visual requirements such as bold "
        "type, physical type size, contrast, placement, and complete regulatory "
        "eligibility remain human-review items in this prototype."
    )

single_tab, batch_tab = st.tabs(["Single label", "Batch review"])


def status_message(status: str, elapsed: float) -> None:
    if status == "PASS":
        st.success(f"Automated checks: PASS — completed in {elapsed:.2f} seconds")
    elif status == "REVIEW":
        st.warning(f"Automated checks: REVIEW — completed in {elapsed:.2f} seconds")
    else:
        st.error(f"Automated checks: FAIL — completed in {elapsed:.2f} seconds")


with single_tab:
    left, right = st.columns([1, 1])

    with left:
        st.subheader("Application information")
        beverage_type = st.selectbox(
            "Beverage type",
            ["Distilled spirits", "Wine", "Malt beverage"],
            help="Prototype validates common label fields; beverage-specific rules are not fully automated.",
        )
        brand_name = st.text_input("Brand name", value="OLD TOM DISTILLERY")
        class_type = st.text_input("Class / type", value="Kentucky Straight Bourbon Whiskey")
        abv = st.number_input("Alcohol by volume (ABV %)", min_value=0.0, max_value=100.0, value=45.0, step=0.1)
        net_contents = st.text_input("Net contents", value="750 mL")

    with right:
        st.subheader("Label image")
        uploaded = st.file_uploader(
            "Upload PNG, JPG, or JPEG",
            type=["png", "jpg", "jpeg"],
            key="single_upload",
        )
        if uploaded is not None:
            st.image(uploaded, caption=uploaded.name, use_container_width=True)

    verify = st.button("Verify label", type="primary", use_container_width=True)

    if verify:
        if uploaded is None:
            st.error("Upload a label image before running verification.")
        elif not brand_name.strip() or not class_type.strip() or not net_contents.strip():
            st.error("Complete the application fields before running verification.")
        else:
            start = time.perf_counter()
            try:
                image = Image.open(uploaded)
                processed = preprocess_image(image)
                ocr = run_ocr(processed)
                checks = verify_label(
                    text=ocr.text,
                    brand_name=brand_name,
                    class_type=class_type,
                    abv=float(abv),
                    net_contents=net_contents,
                )
                elapsed = time.perf_counter() - start

                status = overall_status(checks)
                status_message(status, elapsed)

                c1, c2 = st.columns(2)
                c1.metric("OCR confidence", f"{ocr.confidence:.0f}%")
                c2.metric("Processing time", f"{elapsed:.2f} sec")

                result_df = pd.DataFrame([x.as_dict() for x in checks])
                st.dataframe(result_df, hide_index=True, use_container_width=True)

                st.info(
                    "Manual visual review remains required for warning-heading boldness, "
                    "type size, contrast, placement, and other beverage-specific requirements."
                )

                with st.expander("OCR extracted text"):
                    st.text(ocr.text or "(No text detected)")
            except Exception as exc:
                st.error(f"Unable to process this image: {exc}")


with batch_tab:
    st.subheader("Batch review")
    st.write(
        "Upload a CSV describing applications and the matching label images. "
        "The CSV must contain: image_filename, brand_name, class_type, abv, net_contents."
    )

    sample_csv = pd.DataFrame(
        [
            {
                "image_filename": "sample_label.png",
                "brand_name": "OLD TOM DISTILLERY",
                "class_type": "Kentucky Straight Bourbon Whiskey",
                "abv": 45.0,
                "net_contents": "750 mL",
            }
        ]
    ).to_csv(index=False)
    st.download_button(
        "Download sample CSV",
        data=sample_csv,
        file_name="sample_applications.csv",
        mime="text/csv",
    )

    csv_file = st.file_uploader("Application CSV", type=["csv"], key="batch_csv")
    label_files = st.file_uploader(
        "Label images",
        type=["png", "jpg", "jpeg"],
        accept_multiple_files=True,
        key="batch_images",
    )

    run_batch = st.button("Run batch review", key="run_batch", use_container_width=True)

    if run_batch:
        if csv_file is None or not label_files:
            st.error("Upload both the application CSV and the corresponding label images.")
        else:
            try:
                apps = pd.read_csv(csv_file)
                required = {"image_filename", "brand_name", "class_type", "abv", "net_contents"}
                missing = sorted(required - set(apps.columns))
                if missing:
                    st.error("CSV is missing required columns: " + ", ".join(missing))
                else:
                    by_name = {f.name: f for f in label_files}
                    output_rows = []
                    progress = st.progress(0.0, text="Processing labels...")

                    for idx, row in apps.iterrows():
                        filename = str(row["image_filename"])
                        base = {
                            "image_filename": filename,
                            "brand_name": row["brand_name"],
                        }

                        if filename not in by_name:
                            output_rows.append(
                                {
                                    **base,
                                    "status": "ERROR",
                                    "ocr_confidence": "",
                                    "processing_seconds": "",
                                    "details": "Matching image was not uploaded.",
                                }
                            )
                            progress.progress((idx + 1) / len(apps), text=f"Processed {idx + 1}/{len(apps)}")
                            continue

                        start = time.perf_counter()
                        try:
                            image = Image.open(by_name[filename])
                            processed = preprocess_image(image)
                            ocr = run_ocr(processed)
                            checks = verify_label(
                                text=ocr.text,
                                brand_name=str(row["brand_name"]),
                                class_type=str(row["class_type"]),
                                abv=float(row["abv"]),
                                net_contents=str(row["net_contents"]),
                            )
                            elapsed = time.perf_counter() - start
                            status = overall_status(checks)
                            detail = " | ".join(
                                f"{c.field}: {c.status} ({c.detail})" for c in checks
                            )
                            output_rows.append(
                                {
                                    **base,
                                    "status": status,
                                    "ocr_confidence": round(ocr.confidence, 1),
                                    "processing_seconds": round(elapsed, 2),
                                    "details": detail,
                                }
                            )
                        except Exception as exc:
                            output_rows.append(
                                {
                                    **base,
                                    "status": "ERROR",
                                    "ocr_confidence": "",
                                    "processing_seconds": "",
                                    "details": str(exc),
                                }
                            )

                        progress.progress((idx + 1) / len(apps), text=f"Processed {idx + 1}/{len(apps)}")

                    progress.empty()
                    results = pd.DataFrame(output_rows)
                    st.dataframe(results, hide_index=True, use_container_width=True)
                    st.download_button(
                        "Download results CSV",
                        data=results.to_csv(index=False),
                        file_name="ttb_label_verification_results.csv",
                        mime="text/csv",
                    )
            except Exception as exc:
                st.error(f"Unable to process batch: {exc}")

st.divider()
st.caption(
    "Prototype design goal: fast, explainable pre-screening with no document retention "
    "and no outbound AI inference dependency at runtime."
)
