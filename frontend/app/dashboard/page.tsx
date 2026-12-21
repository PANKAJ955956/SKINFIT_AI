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
import { links } from "@/components/Navbar";
export default function Dashboard() {
  const { run, notice } = useTask(),
    [left, first] = useState(0),
    [right, second] = useState(1),
    [user, set] = useState<User>(),
    [logs, log] = useState<ProgressSummary>(),
    [skin, scan] = useState<SkinAssessment[]>([]),
    [body, pose] = useState<BodyAssessment[]>([]);
  useEffect(() => {
    run(async () => {
      const [u, l, s, b] = await Promise.all([
        api.getMe(),
        api.getProgress(),
        api.getSkinAssessments(),
        api.getBodyHistory(),
      ]);
      set(u);
      log(l);
      scan(s.filter((x) => x.confidence_score == null));
      pose(
        b.filter(
          (x) =>
            (x.shoulder_tilt_deg != null || x.neck_inclination_deg != null) &&
            x.posture_score == null,
        ),
      );
    });
  }, [run]);
  return (
    <Desk title={user ? "Hello, " + user.full_name : "Your day"}>
      {notice}
      <div className="cards">
        {[
          ["Skin reports", skin.length, "skin-analysis"],
          ["Journal streak", logs?.current_streak_days, "progress"],
          ["Pose records", body.length, "body-analysis"],
        ].map(([t, n, p]) => (
          <Link href={"/" + p} className="tile" key={t}>
            {t}
            <h2>{user ? n : "—"} ↗</h2>
          </Link>
        ))}
      </div>
      <div className="row">
        {links.slice(1).map(([p, n]) => (
          <Link key={p} href={"/" + p}>
            {n}
          </Link>
        ))}
      </div>
      {skin.length > 1 && (
        <div className="split">
          {[left, right].map((index, slot) => (
            <label key={slot}>
              Compare report {slot + 1}
              <select
                value={index}
                onChange={(e) =>
                  (slot ? second : first)(Number(e.target.value))
                }
              >
                {skin.map((x, i) => (
                  <option key={x.id} value={i}>
                    {new Date(x.created_at).toLocaleString()}
                  </option>
                ))}
              </select>
            </label>
          ))}
        </div>
      )}
      <div className="split">
        {(skin.length > 1 ? [skin[left], skin[right]] : skin).map(
          (x, index) => (
            <article key={index} className="panel">
              <h2>{new Date(x.created_at).toLocaleDateString()}</h2>
              {x.summary}
              <p>
                Sharpness {x.sharpness_score} · Texture contrast{" "}
                {x.texture_score ?? "—"}
              </p>
              <p>{x.limitations.join(" ")}</p>
              {x.image_id && (
                <button
                  onClick={() =>
                    run(async () => {
                      const { url } = await api.request<{ url: string }>(
                        "/account/images/" + x.image_id,
                      );
                      window.location.assign(url);
                    })
                  }
                >
                  View saved original
                </button>
              )}
            </article>
          ),
        )}
      </div>
      {body.slice(0, 5).map((x) => (
        <p key={x.id}>
          {x.created_at.slice(0, 10)} ·{" "}
          {x.neck_inclination_deg != null ? (
            <>Side angle {x.neck_inclination_deg}°</>
          ) : (
            <>
              Shoulders {x.shoulder_tilt_deg}° · Torso {x.torso_inclination_deg}
              °
            </>
          )}
        </p>
      ))}
      {user && !skin.length && (
        <p>Your first successful skin report will appear here.</p>
      )}
    </Desk>
  );
}
