import cv2
import numpy as np
from skin_analysis import analyze_skin


def skin_concerns(face):
    """Return skin concerns as {name: (score, level, tip)}."""
    metrics = analyze_skin(face)

    if metrics is None:
        raise ValueError("Not enough visible skin pixels for analysis.")

    concerns = {
        "Redness": (
            metrics["redness"],
            "Noticeable redness may benefit from gentle skincare."
        ),
        "Oiliness": (
            metrics["oiliness"],
            "Consider a gentle cleanser and lightweight moisturiser."
        ),
        "Dark spots": (
            metrics["spots"] * 5,
            "Daily sunscreen may help prevent further pigmentation."
        ),
        "Texture": (
            100 - metrics["smoothness"],
            "Gentle skincare and moisturising may help improve texture."
        ),
        "Uneven tone": (
            100 - metrics["evenness"],
            "Use gentle skincare and daily sun protection."
        ),
    }

    result = {}

    for name, (score, tip) in concerns.items():
        score = float(np.clip(score, 0, 100))

        if score < 25:
            level = "Low"
        elif score < 55:
            level = "Moderate"
        else:
            level = "High"

        result[name] = (score, level, tip)

    return result


def undertone(face):
    """Estimate warm, cool or neutral undertone from visible skin pixels."""
    if face is None or face.size == 0:
        return "neutral"

    ycrcb = cv2.cvtColor(face, cv2.COLOR_BGR2YCrCb)
    mask = cv2.inRange(ycrcb, (0, 133, 77), (255, 173, 127))

    pixels = mask > 0

    if pixels.sum() < 100:
        return "neutral"

    lab = cv2.cvtColor(face, cv2.COLOR_BGR2LAB).astype(np.float32)

    a = float(np.median(lab[..., 1][pixels])) - 128
    b = float(np.median(lab[..., 2][pixels])) - 128

    # Approximate colour-temperature heuristic.
    score = b + 0.25 * a

    if score > 16:
        return "warm"
    elif score < 9:
        return "cool"

    return "neutral"


def color_advice(ita, under):
    """Return colour palettes in the format expected by the UI."""

    palettes = {
        "warm": {
            "best": [
                ("Olive", "#808000"),
                ("Coral", "#FF7F50"),
                ("Cream", "#FFFDD0"),
                ("Terracotta", "#E2725B"),
                ("Mustard", "#D4A017"),
            ],
            "avoid": [
                ("Icy Blue", "#D6F1FF"),
                ("Cool Lavender", "#C4A1FF"),
                ("Silver Grey", "#C0C0C0"),
            ],
        },
        "cool": {
            "best": [
                ("Emerald", "#50C878"),
                ("Navy", "#000080"),
                ("Plum", "#8E4585"),
                ("Burgundy", "#800020"),
                ("Royal Blue", "#4169E1"),
            ],
            "avoid": [
                ("Mustard", "#D4A017"),
                ("Orange", "#FF8C00"),
                ("Warm Beige", "#DCC6A0"),
            ],
        },
        "neutral": {
            "best": [
                ("Teal", "#008080"),
                ("Soft Rose", "#F4C2C2"),
                ("Sage", "#9CAF88"),
                ("Dusty Blue", "#6699CC"),
                ("Mauve", "#E0B0FF"),
            ],
            "avoid": [
                ("Neon Yellow", "#FFFF33"),
                ("Neon Orange", "#FF5F1F"),
            ],
        },
    }

    under = str(under).lower()

    if under not in palettes:
        under = "neutral"

    note = (
        f"Suggested colours for a {under} undertone. "
        "These are approximate style suggestions, not a scientific colour assessment."
    )

    if ita is not None:
        note += " Skin-depth estimates can also be affected by lighting and camera quality."

    return palettes[under], note


def exercise_plan(age, bmi, activity):
    if age < 18:
        return [
            "Aim for enjoyable daily physical activity.",
            "Include age-appropriate outdoor play and movement.",
            "Avoid restrictive exercise or dieting plans."
        ]

    plan = [
        "Include regular walking or other moderate activity.",
        "Include strength exercises twice a week if appropriate.",
        "Allow recovery time and maintain adequate hydration."
    ]

    if activity == "Sedentary":
        plan.insert(0, "Start with short 10-15 minute walks and gradually increase.")

    if bmi >= 30:
        plan.append("Choose low-impact activities such as walking or swimming.")

    return plan