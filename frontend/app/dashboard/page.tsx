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
        b.filter((x) => x.shoulder_tilt_deg != null && x.posture_score == null),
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
      <div className="split">
        {skin.slice(0, 2).map((x) => (
          <article key={x.id} className="panel">
            <h2>{new Date(x.created_at).toLocaleDateString()}</h2>
            {x.summary}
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
        ))}
      </div>
      {body.slice(0, 5).map((x) => (
        <p key={x.id}>
          {x.created_at.slice(0, 10)} · Shoulders {x.shoulder_tilt_deg}° · Torso{" "}
          {x.torso_inclination_deg}°
        </p>
      ))}
      {user && !skin.length && (
        <p>Your first successful skin report will appear here.</p>
      )}
    </Desk>
  );
}
