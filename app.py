import sys
import threading
from pathlib import Path

import cv2
import joblib
import numpy as np
import streamlit as st
from PIL import Image
from streamlit_webrtc import webrtc_streamer, VideoProcessorBase

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "ml_age"))

from features import handcrafted

MODEL_PATH = ROOT / "models" / "agegroup_ml.joblib"
YUNET_PATH = ROOT / "app_pro" / "face_detection_yunet_2023mar.onnx"

st.set_page_config(
    page_title="AGESENSE AI",
    page_icon="🧠",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #090d1c, #15102b, #101c35);
    color: #f5f5ff;
}
h1, h2, h3 {
    color: #c4b5fd !important;
}
div[data-testid="stMetric"] {
    background: #1b2040;
    border: 1px solid #5145a8;
    padding: 15px;
    border-radius: 12px;
}
.stButton button {
    background: linear-gradient(90deg, #7047eb, #2563eb);
    color: white;
    border-radius: 10px;
    border: none;
}
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def load_model():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Model not found: {MODEL_PATH}")

    if not YUNET_PATH.exists():
        raise FileNotFoundError(f"YuNet model not found: {YUNET_PATH}")

    saved = joblib.load(MODEL_PATH)

    if saved["features"] != "handcrafted":
        raise ValueError("This application currently expects handcrafted features.")

    if saved["groups"] != [
        "0-6", "7-12", "13-19", "20-25",
        "26-32", "33-45", "46-60", "61+"
    ]:
        raise ValueError("The saved model has unexpected age groups.")

    return saved


saved = load_model()
model = saved["pipeline"]
groups = saved["groups"]

prediction_lock = threading.Lock()


def create_detector():
    return cv2.FaceDetectorYN_create(
        str(YUNET_PATH),
        "",
        (320, 320),
        0.6,
        0.3,
        5000
    )


def predict_face(face_bgr):
    rgb = cv2.cvtColor(face_bgr, cv2.COLOR_BGR2RGB)
    pil_face = Image.fromarray(rgb)

    features = handcrafted(pil_face).reshape(1, -1)

    with prediction_lock:
        probabilities = model.predict_proba(features)[0]

    best = int(np.argmax(probabilities))
    class_index = int(model.classes_[best])

    return groups[class_index], float(probabilities[best])


def process_image(image_bgr, detector):
    height, width = image_bgr.shape[:2]
    detector.setInputSize((width, height))

    _, faces = detector.detect(image_bgr)

    result = image_bgr.copy()
    predictions = []

    if faces is None:
        return result, predictions

    for face in faces:
        x, y, w, h = [int(v) for v in face[:4]]

        margin = int(0.20 * max(w, h))

        x1 = max(0, x - margin)
        y1 = max(0, y - margin)
        x2 = min(width, x + w + margin)
        y2 = min(height, y + h + margin)

        crop = image_bgr[y1:y2, x1:x2]

        if crop.size == 0:
            continue

        group, score = predict_face(crop)

        predictions.append({
            "group": group,
            "score": score
        })

        cv2.rectangle(
            result,
            (x, y),
            (x + w, y + h),
            (170, 100, 255),
            2
        )

        label = f"{group} | {score * 100:.0f}%"

        cv2.putText(
            result,
            label,
            (x, max(25, y - 10)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 220, 100),
            2
        )

    return result, predictions


class AgeSenseProcessor(VideoProcessorBase):

    def __init__(self):
        self.detector = create_detector()

    def recv(self, frame):
        image = frame.to_ndarray(format="bgr24")

        try:
            result, _ = process_image(image, self.detector)
        except Exception:
            result = image.copy()
            cv2.putText(
                result,
                "Prediction error",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 0, 255),
                2
            )

        return frame.from_ndarray(result, format="bgr24")


st.title("🧠 AGESENSE AI")
st.caption("Machine Learning Based Age Group Classification")

st.sidebar.title("AGESENSE AI")
page = st.sidebar.radio(
    "Navigation",
    ["Home", "Live Camera", "Image Prediction", "About Model"]
)

if page == "Home":

    st.header("Welcome to AGESENSE AI")

    st.write(
        "An age-group classification application using "
        "computer vision and machine learning."
    )

    c1, c2, c3 = st.columns(3)

    c1.metric("Age Groups", "8")
    c2.metric("Classifier", "SVM")
    c3.metric("Feature Method", "HOG + HSV + LBP")

    st.subheader("Supported Age Groups")

    columns = st.columns(4)

    for i, group in enumerate(groups):
        columns[i % 4].info(group)

    st.warning(
        "AGESENSE AI predicts age groups only. "
        "It does not predict exact ages."
    )


elif page == "Live Camera":

    st.header("Live Camera Detection")

    st.write(
        "Allow camera permission in your browser, "
        "then start the webcam."
    )

    webrtc_streamer(
        key="agesense-live-camera",
        video_processor_factory=AgeSenseProcessor,
        rtc_configuration={
            "iceServers": [
                {"urls": ["stun:stun.l.google.com:19302"]}
            ]
        },
        media_stream_constraints={
            "video": True,
            "audio": False
        },
        async_processing=True
    )

    st.caption(
        "Face detection and age-group prediction run on live video frames."
    )


elif page == "Image Prediction":

    st.header("Image Age-Group Prediction")

    uploaded = st.file_uploader(
        "Upload a face image",
        type=["jpg", "jpeg", "png", "webp"]
    )

    if uploaded is not None:

        image = Image.open(uploaded).convert("RGB")
        image_bgr = cv2.cvtColor(
            np.asarray(image),
            cv2.COLOR_RGB2BGR
        )

        st.image(image, caption="Uploaded Image", width=400)

        if st.button("Predict Age Groups"):

            detector = create_detector()

            try:
                result, predictions = process_image(
                    image_bgr,
                    detector
                )

                st.image(
                    cv2.cvtColor(result, cv2.COLOR_BGR2RGB),
                    caption="Detection Results"
                )

                if predictions:
                    st.subheader("Prediction Results")

                    for i, prediction in enumerate(predictions, 1):
                        st.success(
                            f"Face {i}: Age Group {prediction['group']}"
                        )
                        st.caption(
                            "SVM probability output: "
                            f"{prediction['score'] * 100:.2f}% "
                            "(not calibrated confidence)"
                        )
                else:
                    st.warning(
                        "No face detected. Try a clearer, front-facing image."
                    )

            except Exception as error:
                st.error(f"Prediction failed: {error}")


elif page == "About Model":

    st.header("Machine Learning Model")

    st.write("Classifier:", saved["classifier"])
    st.write("Feature extraction:", saved["features"])
    st.write("Number of classes:", len(groups))

    st.subheader("Model Pipeline")

    st.code(
        "Face Detection (YuNet)\n"
        "       ↓\n"
        "Face Image Preprocessing\n"
        "       ↓\n"
        "HOG + HSV + LBP Features\n"
        "       ↓\n"
        "StandardScaler\n"
        "       ↓\n"
        "PCA (95% variance)\n"
        "       ↓\n"
        "SVM (RBF Kernel)\n"
        "       ↓\n"
        "Eight Age Groups"
    )

    st.write("Supported classes:")

    for group in groups:
        st.write("- " + group)

    st.info(
        "This system estimates an age category, not an exact age."
    )
