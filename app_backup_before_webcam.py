import sys
from pathlib import Path

import cv2
import joblib
import numpy as np
import streamlit as st
from PIL import Image

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "ml_age"))

from features import handcrafted

MODEL_PATH = ROOT / "models" / "agegroup_ml.joblib"

st.set_page_config(
    page_title="AGESENSE AI",
    page_icon="🧠",
    layout="wide"
)

@st.cache_resource
def load_model():
    saved = joblib.load(MODEL_PATH)
    return saved

saved = load_model()
model = saved["pipeline"]
groups = saved["groups"]

st.title("AGESENSE AI")
st.caption("Machine Learning Based Age Group Classification")

st.sidebar.title("Navigation")
page = st.sidebar.radio(
    "Choose a section",
    ["Home", "Image Prediction", "About Model"]
)

if page == "Home":
    st.subheader("Welcome to AGESENSE AI")
    st.write(
        "Upload a face image to estimate its age group "
        "using a machine-learning model."
    )
    st.info("The application predicts age groups, not exact ages.")

elif page == "Image Prediction":
    st.subheader("Upload an Image")

    uploaded = st.file_uploader(
        "Choose a face image",
        type=["jpg", "jpeg", "png", "webp"]
    )

    if uploaded:
        image = Image.open(uploaded).convert("RGB")
        st.image(image, caption="Uploaded Image", width=350)

        if st.button("Predict Age Group"):
            features = handcrafted(image).reshape(1, -1)
            probabilities = model.predict_proba(features)[0]
            index = int(np.argmax(probabilities))

            st.success(f"Predicted Age Group: {groups[index]}")
            st.metric(
                "Model probability output",
                f"{probabilities[index] * 100:.2f}%"
            )
            st.caption(
                "This probability is the SVM model's estimated output, "
                "not a calibrated confidence guarantee."
            )

elif page == "About Model":
    st.subheader("Model Information")
    st.write("Classifier:", saved["classifier"])
    st.write("Feature extraction:", saved["features"])
    st.write("Number of age groups:", len(groups))

    st.write("Age groups:")
    st.write(", ".join(groups))

    st.info(
        "The model uses HOG, HSV colour histograms and LBP "
        "features followed by StandardScaler, PCA and SVM."
    )
