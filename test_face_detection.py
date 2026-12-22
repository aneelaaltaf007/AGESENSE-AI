import cv2

model = r"app_pro\face_detection_yunet_2023mar.onnx"

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("ERROR: Camera not available")
    raise SystemExit

detector = cv2.FaceDetectorYN.create(
    model, "", (640, 480),
    0.4, 0.3, 5000
)

print("Look directly at the camera.")
print("Keep your face visible with good lighting.")

for i in range(30):
    ok, frame = cap.read()

    if not ok:
        print("Could not capture frame")
        break

    h, w = frame.shape[:2]
    detector.setInputSize((w, h))

    _, faces = detector.detect(frame)

    count = 0 if faces is None else len(faces)
    print(f"Frame {i+1}: Faces detected = {count}")

    if faces is not None:
        for face in faces:
            x, y, fw, fh = map(int, face[:4])
            confidence = float(face[-1])
            print("Confidence:", round(confidence, 3))

            cv2.rectangle(
                frame, (x, y), (x + fw, y + fh),
                (0, 255, 0), 2
            )

    cv2.imshow("AGESENSE AI - Face Detection Test", frame)

    if cv2.waitKey(100) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
