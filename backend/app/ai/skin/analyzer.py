import base64
import cv2
import numpy as np
from app.ai.vision.image_utils import (
    load_image_from_bytes,
    compute_image_metrics,
    detect_face_opencv,
)
from app.ai.vision.registry import landmarks

REGIONS = {
    "forehead": [109, 10, 338, 296, 9, 66],
    "left_cheek": [280, 330, 425, 352, 345],
    "right_cheek": [50, 101, 205, 123, 116],
    "nose": [6, 98, 2, 327],
    "chin": [83, 313, 400, 152, 176],
}


class SkinAnalyzer:
    def check_quality(self, image_bytes):
        image = load_image_from_bytes(image_bytes)
        faces = detect_face_opencv(image)
        box = faces[0] if len(faces) == 1 else None
        roi = image
        notes = []
        if box:
            x, y, w, h = [box[k] for k in ("x", "y", "width", "height")]
            roi = image[y : y + h, x : x + w]
            if w < 180:
                notes.append("Move closer.")
        else:
            notes.append("Show one front-facing face.")
        metrics = compute_image_metrics(roi)
        if metrics["is_blurry"]:
            notes.append("Hold steady and refocus.")
        if metrics["lighting_condition"] != "good":
            notes.append("Use diffuse daylight.")
        return dict(
            **metrics,
            is_valid=not notes,
            face_detected=bool(faces),
            face_count=len(faces),
            face_bounding_box=box,
            feedback_messages=notes,
        )

    def analyze_skin(self, image_bytes, user_id):
        q = self.check_quality(image_bytes)
        if not q["is_valid"]:
            raise ValueError(" ".join(q["feedback_messages"]))
        image = load_image_from_bytes(image_bytes)
        pts = landmarks("face", image)[:, :2]
        h, w = image.shape[:2]
        if not np.isfinite(pts).all() or (pts < 0).any() or (pts >= [w, h]).any():
            raise ValueError("Keep face inside the frame.")
        dx, dy = pts[263] - pts[33]
        transform = cv2.getRotationMatrix2D(
            tuple(pts[1]), np.degrees(np.arctan2(dy, dx)), 1
        )
        image = cv2.warpAffine(image, transform, (w, h))
        pts = cv2.transform(pts[None], transform)[0].astype(np.int32)
        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
        annotated = image.copy()
        findings = []
        summaries = []
        texture = []
        gray = lab[:, :, 0]
        residual = cv2.absdiff(gray, cv2.GaussianBlur(gray, (7, 7), 1.4))
        for name, indices in REGIONS.items():
            hull = cv2.convexHull(pts[indices])
            mask = np.zeros((h, w), np.uint8)
            cv2.fillConvexPoly(mask, hull, 255)
            values = lab[mask > 0]
            if len(values) < 100:
                raise ValueError("Insufficient skin detail.")
            light, red, _ = np.median(values, axis=0)
            texture.append(float(residual[mask > 0].mean()))
            summaries.append(f"{name.replace('_', ' ')} L {light:.0f}, a {red:.0f}")
            cv2.polylines(annotated, [hull], True, (150, 230, 150), 2)
            for label, test in [
                ("red contrast", lab[:, :, 1] > red + 12),
                ("dark contrast", lab[:, :, 0] < light - 28),
            ]:
                contours, _ = cv2.findContours(
                    (test * mask).astype("uint8"),
                    cv2.RETR_EXTERNAL,
                    cv2.CHAIN_APPROX_SIMPLE,
                )
                for c in sorted(contours, key=cv2.contourArea, reverse=True)[:10]:
                    if cv2.contourArea(c) < 6:
                        continue
                    x, y, b, d = cv2.boundingRect(c)
                    cv2.rectangle(annotated, (x, y), (x + b, y + d), (130, 30, 220), 1)
                    findings.append(
                        dict(
                            feature_type=label,
                            anatomical_region=name,
                            bounding_box=dict(x=x, y=y, width=b, height=d),
                            severity="ungraded",
                            confidence=None,
                        )
                    )
        for point in pts:
            cv2.circle(annotated, tuple(point), 1, (255, 230, 180), -1)
        return dict(
            overall_clarity_score=None,
            estimated_skin_type=None,
            ita_angle=None,
            skin_tone_label=None,
            lighting_quality=q["lighting_condition"],
            sharpness_score=q["sharpness_score"],
            confidence_score=None,
            acne_count=None,
            pigmentation_count=None,
            wrinkle_score=None,
            texture_score=round(float(np.mean(texture)), 2),
            findings=findings,
            summary=f"{len(findings)} local contrast regions. Median OpenCV Lab channels (0–255) · "
            + " · ".join(summaries),
            limitations=[
                "Heuristic contrast only. Lighting, makeup and shadows affect measurements. Acne, pigmentation, pores and fine lines cannot be determined."
            ],
            annotated_image_url="data:image/jpeg;base64,"
            + base64.b64encode(cv2.imencode(".jpg", annotated)[1]).decode(),
        )


skin_analyzer = SkinAnalyzer()
