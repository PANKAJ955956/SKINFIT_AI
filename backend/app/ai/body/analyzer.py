import math
from typing import Dict, Any, Optional
import numpy as np

from app.ai.vision.image_utils import load_image_from_bytes


class BodyPostureAnalyzer:
    """
    Computer Vision posture analysis and biometric wellness calculator.
    Uses two-dimensional pose geometry and adult BMI screening categories.
    """

    @staticmethod
    def calculate_bmi(
        height_cm: float,
        weight_kg: float,
        age: Optional[int] = None,
        gender: Optional[str] = "unspecified",
    ) -> Dict[str, Any]:
        """Compute a screening ratio and optional adult energy estimates."""
        if height_cm <= 0 or weight_kg <= 0:
            raise ValueError("Height and weight must be positive non-zero values.")

        height_m = height_cm / 100.0
        bmi = round(weight_kg / (height_m**2), 1)

        if not age or age < 20:
            return dict(
                bmi=bmi,
                category="age_review_required",
                healthy_weight_range_kg={},
                safeguards=[
                    "Adult ranges require age 20+. For people under 18 seek pediatric guidance."
                ],
            )
        # WHO BMI Classification
        if bmi < 18.5:
            category = "underweight"
        elif 18.5 <= bmi < 25.0:
            category = "normal_weight"
        elif 25.0 <= bmi < 30.0:
            category = "overweight"
        elif 30.0 <= bmi < 35.0:
            category = "obesity_class_1"
        elif 35.0 <= bmi < 40.0:
            category = "obesity_class_2"
        else:
            category = "obesity_class_3"

        # Healthy weight range (BMI 18.5 - 24.9)
        min_healthy_wt = round(18.5 * (height_m**2), 1)
        max_healthy_wt = round(24.9 * (height_m**2), 1)

        safeguards = []
        if age and age < 18:
            safeguards.append(
                "User is under 18. Automated weight reduction diets are disabled. Emphasizing balanced growth and nutrition."
            )

        if bmi < 18.5:
            safeguards.append(
                "BMI is in the underweight range. Calorie deficit targets are strictly contraindicated. Guidance focuses on nutrient density."
            )
        elif bmi >= 35.0:
            safeguards.append(
                "BMI indicates severe obesity. Medical clearance from a healthcare provider is strongly recommended before beginning high-intensity regimens."
            )

        # Estimated Basal Metabolic Rate (Mifflin-St Jeor)
        bmr = None
        tdee_sedentary = None
        if age and age >= 20 and not safeguards and gender in ("male", "female"):
            if gender and gender.lower() == "male":
                bmr = round((10 * weight_kg) + (6.25 * height_cm) - (5 * age) + 5, 0)
            elif gender and gender.lower() == "female":
                bmr = round((10 * weight_kg) + (6.25 * height_cm) - (5 * age) - 161, 0)
            else:
                # Average neutral formula
                bmr = round((10 * weight_kg) + (6.25 * height_cm) - (5 * age) - 78, 0)

            tdee_sedentary = round(bmr * 1.2, 0)

        return {
            "bmi": bmi,
            "category": category,
            "healthy_weight_range_kg": {"min": min_healthy_wt, "max": max_healthy_wt},
            "safeguards": safeguards,
            "bmr_calories_est": bmr,
            "tdee_sedentary_est": tdee_sedentary,
        }

    def analyze_pose(self, image_bytes, view="front"):
        from app.ai.vision.registry import landmarks
        from app.ai.vision.image_utils import compute_image_metrics

        image = load_image_from_bytes(image_bytes)
        m = compute_image_metrics(image)
        if m["is_blurry"] or m["lighting_condition"] != "good":
            raise ValueError("Refocus in even light.")
        points = landmarks("pose", image)
        h, w = image.shape[:2]
        if view == "side":
            side = max(
                ([7, 11, 23, 27], [8, 12, 24, 28]), key=lambda ids: min(points[ids, 2])
            )
            if any(
                not (0 <= x < w and 0 <= y < h and v >= 0.6) for x, y, v in points[side]
            ):
                raise ValueError("Show ear, shoulder, hip and ankle in profile")
            ear, shoulder, hip, ankle = points[side, :2]
            if (
                shoulder[1] - ear[1] < 15
                or hip[1] - shoulder[1] < 50
                or abs(points[11, 0] - points[12, 0]) > 0.35 * (hip[1] - shoulder[1])
            ):
                raise ValueError("Stand in profile")
            angle = math.degrees(
                math.atan2(abs(ear[0] - shoulder[0]), shoulder[1] - ear[1])
            )
            return dict(
                is_valid_pose=True,
                posture_score=None,
                neck_inclination_deg=round(angle, 1),
                keypoints=[
                    dict(name=str(i), x=x / w, y=y / h, visibility=v)
                    for i, (x, y, v) in enumerate(points)
                ],
                limitations=[
                    "Absolute ear-to-shoulder angle from vertical. Camera tilt and head rotation affect it. This does not measure spinal curvature."
                ],
            )
        ids = [11, 12, 23, 24, 27, 28]
        if any(not (0 <= x < w and 0 <= y < h and v >= 0.6) for x, y, v in points[ids]):
            raise ValueError("Include both shoulders, hips and ankles.")
        l, r, a, b = points[ids[:4], :2]
        dx, dy = np.abs(l - r)
        tx, ty = np.abs((l + r - a - b) / 2)
        if dx < 30 or ty < 50:
            raise ValueError("Stand facing the camera.")
        return dict(
            is_valid_pose=True,
            posture_score=None,
            shoulder_tilt_deg=round(math.degrees(math.atan2(dy, dx)), 1),
            torso_inclination_deg=round(math.degrees(math.atan2(tx, ty)), 1),
            keypoints=[
                dict(name=str(i), x=x / w, y=y / h, visibility=v)
                for i, (x, y, v) in enumerate(points)
            ],
            limitations=[
                "2D camera angles only. A front view cannot measure forward head position or spinal curvature."
            ],
        )


body_analyzer = BodyPostureAnalyzer()
