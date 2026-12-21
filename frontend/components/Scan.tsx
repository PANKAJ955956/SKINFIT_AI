"use client";
import { useState, useEffect } from "react";
import Link from "next/link";
import { Desk, useTask, list } from "@/components/Desk";
import { api } from "@/services/api";
import type {
  User,
  UserProfile,
  Product,
  Recommendation,
  PoseAnalysis,
  SkinAssessment,
  ProgressSummary,
  ChatMessage,
  BodyAssessment,
  QualityCheckResult,
  Exercise,
} from "@/types";
import { WebcamCapture } from "@/components/WebcamCapture";
import { ImageUploader } from "@/components/ImageUploader";
export default function Scan({ body = false }: { body?: boolean }) {
  const { run, busy, notice } = useTask(),
    [file, pick] = useState<Blob>(),
    [src, url] = useState(""),
    [side, profile] = useState(false),
    [camera, cam] = useState(false),
    [q, quality] = useState<QualityCheckResult>(),
    [skin, set] = useState<SkinAssessment>(),
    [pose, show] = useState<PoseAnalysis>(),
    [bmi, calc] = useState("");
  useEffect(() => {
    if (file) {
      const u = URL.createObjectURL(file);
      url(u);
      return () => URL.revokeObjectURL(u);
    }
  }, [file]);
  function select(b: Blob) {
    cam(false);
    pick(b);
    quality(undefined);
    set(undefined);
    show(undefined);
  }
  return (
    <Desk title={body ? "Posture check" : "Skin scan"}>
      <p>
        {body
          ? side
            ? "Keep the camera level. Stand sideways with your full body in view."
            : "Stand facing a level camera, both ankles visible. Add height and weight to Profile for pose history."
          : "Face the camera in daylight without filters. Remove glasses and keep still."}{" "}
        Review <Link href="/privacy">image permissions</Link> before sending.
      </p>
      {body && (
        <label>
          <input
            type="checkbox"
            checked={side}
            onChange={(e) => {
              profile(e.target.checked);
              show(undefined);
              pick(undefined);
            }}
          />
          Side view · turn fully sideways with ear, shoulder, hip and ankle
          visible
        </label>
      )}
      {notice}
      <div className="split">
        <div className="panel">
          <button onClick={() => cam(!camera)}>
            {camera ? "Close camera" : "Open camera"}
          </button>
          {camera ? (
            <WebcamCapture
              onCapture={select}
              overlayType={body ? "body" : "face"}
            />
          ) : (
            <ImageUploader
              key={String(side)}
              onClear={() => {
                pick(undefined);
                set(undefined);
                show(undefined);
                quality(undefined);
              }}
              onFileSelected={select}
            />
          )}
          {file && (
            <>
              <img src={src} alt="Selected original" />
              <button
                disabled={busy}
                onClick={() =>
                  run(async () => {
                    if (body) {
                      show(await api.analyzePose(file, side));
                      return;
                    }
                    const result = await api.checkSkinQuality(file);
                    quality(result);
                    if (result.is_valid) set(await api.analyzeSkin(file));
                  })
                }
              >
                Send for analysis
              </button>
            </>
          )}
        </div>
        <div className="panel">
          <h2>Report</h2>
          {!q && !pose && "Your measurements will appear here after analysis."}
          {q && (
            <p>
              {q.lighting_condition} · Sharpness {q.sharpness_score} ·{" "}
              {q.feedback_messages.join(" ")}
            </p>
          )}
          {skin && (
            <>
              <img
                src={skin.annotated_image_url}
                alt="Landmarks, region outlines and contrast boxes"
              />
              <p>{skin.summary}</p>
              <p>
                Fine texture contrast · {skin.texture_score} intensity units.
                Focus affects this value.
              </p>
              <details>
                <summary>Regional observations</summary>
                {skin.findings?.map((r, i) => (
                  <p key={i}>
                    {r.anatomical_region} · {r.feature_type} ·{" "}
                    {r.bounding_box.width} × {r.bounding_box.height} px
                  </p>
                ))}
              </details>
              {skin.limitations.join(" ")}
            </>
          )}
          {pose && (
            <>
              <div style={{ position: "relative" }}>
                <img src={src} alt="Alignment" />
                <svg
                  viewBox="0 0 100 100"
                  preserveAspectRatio="none"
                  className="absolute inset-0 w-full h-full"
                >
                  {side
                    ? (() => {
                        const p = pose.keypoints,
                          i =
                            Math.min(
                              p[7].visibility,
                              p[11].visibility,
                              p[23].visibility,
                              p[27].visibility,
                            ) >=
                            Math.min(
                              p[8].visibility,
                              p[12].visibility,
                              p[24].visibility,
                              p[28].visibility,
                            )
                              ? 0
                              : 1;
                        return (
                          <polyline
                            points={[7, 11, 23, 27]
                              .map(
                                (j) =>
                                  p[j + i].x * 100 + "," + p[j + i].y * 100,
                              )
                              .join(" ")}
                            fill="none"
                            stroke="#ff2082"
                            strokeWidth=".7"
                          />
                        );
                      })()
                    : [
                        [11, 12],
                        [23, 24],
                        [11, 23],
                        [12, 24],
                      ].map(([a, b]) => (
                        <line
                          key={a + "-" + b}
                          stroke="#ff2082"
                          strokeWidth=".8"
                          x1={100 * pose.keypoints[a].x}
                          y1={100 * pose.keypoints[a].y}
                          x2={100 * pose.keypoints[b].x}
                          y2={100 * pose.keypoints[b].y}
                        />
                      ))}
                </svg>
              </div>
              <p>
                {side ? (
                  <>
                    Ear to shoulder · {pose.neck_inclination_deg}° from vertical
                  </>
                ) : (
                  <>
                    Shoulder tilt {pose.shoulder_tilt_deg}° · Torso{" "}
                    {pose.torso_inclination_deg}°
                  </>
                )}
              </p>
              {pose.limitations.join(" ")}
            </>
          )}
        </div>
      </div>
      {body && (
        <form
          className="panel"
          onSubmit={(e) => {
            e.preventDefault();
            const data = new FormData(e.currentTarget);
            run(async () => {
              const r = await api.calculateBMI({
                height_cm: Number(data.get("Height (cm)")),
                weight_kg: Number(data.get("Weight (kg)")),
                age: Number(data.get("Age")),
              });
              calc([r.bmi, r.category, ...r.safeguards].join(" · "));
            });
          }}
        >
          <h2>BMI screening</h2>Does not distinguish muscle from fat.
          <div className="cards">
            {["Height (cm)", "Weight (kg)", "Age"].map((n) => (
              <label key={n}>
                {n}
                <input
                  required
                  type="number"
                  name={n}
                  step={n === "Age" ? 1 : 0.1}
                />
              </label>
            ))}
          </div>
          <button>Calculate BMI</button>
          <p>{bmi}</p>
        </form>
      )}
    </Desk>
  );
}
