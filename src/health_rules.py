def bmi(weight, height):
    if weight <= 0 or height <= 0:
        raise ValueError("Weight and height must be positive.")

    height_m = height / 100
    return round(weight / (height_m ** 2), 2)


def bmi_category(value):
    if value < 18.5:
        return "Underweight"
    elif value < 25:
        return "Normal"
    elif value < 30:
        return "Overweight"
    return "Obese"


def daily_calories(weight, height, age, gender, activity):
    """Mifflin-St Jeor estimate: returns (BMR, daily calorie estimate)."""

    if min(weight, height, age) <= 0:
        raise ValueError("Weight, height and age must be positive.")

    if gender == "Male":
        bmr = 10 * weight + 6.25 * height - 5 * age + 5
    else:
        bmr = 10 * weight + 6.25 * height - 5 * age - 161

    factors = {
        "Sedentary": 1.2,
        "Light": 1.375,
        "Moderate": 1.55,
        "Active": 1.725,
    }

    factor = factors.get(activity, 1.2)

    return round(bmr, 1), round(bmr * factor, 1)


def water_litres(weight):
    return round(max(1.0, weight * 0.033), 1)


def sleep_range(age):
    if age < 1:
        return 12, 16
    elif age < 3:
        return 11, 14
    elif age < 6:
        return 10, 13
    elif age < 13:
        return 9, 12
    elif age < 18:
        return 8, 10
    elif age < 65:
        return 7, 9
    return 7, 8


def age_group_tips(age):
    if age < 18:
        return [
            "Maintain a balanced diet while growing.",
            "Get sufficient sleep.",
            "Stay physically active.",
        ]
    elif age < 40:
        return [
            "Maintain regular physical activity.",
            "Eat a balanced diet with fruits and vegetables.",
            "Maintain a consistent sleep routine.",
            "Attend routine health check-ups.",
        ]
    elif age < 60:
        return [
            "Monitor blood pressure and cholesterol.",
            "Maintain regular physical activity.",
            "Prioritise sleep and balanced nutrition.",
            "Attend routine health screenings.",
        ]

    return [
        "Maintain mobility with suitable daily activity.",
        "Prioritise balanced nutrition and hydration.",
        "Keep up with recommended health screenings.",
        "Discuss changes in health with a qualified professional.",
    ]


def age_gap_message(apparent_age, actual_age, model_mae=8.0):
    gap = apparent_age - actual_age

    if abs(gap) <= model_mae:
        message = (
            "The estimated age is within the model's typical "
            "prediction error."
        )
    elif gap > 0:
        message = "The model estimates an apparent age above your actual age."
    else:
        message = "The model estimates an apparent age below your actual age."

    return gap, message