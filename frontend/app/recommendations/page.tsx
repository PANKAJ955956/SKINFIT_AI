"use client";
import { useState, useEffect } from "react";
import { RoutineBuilder } from "@/components/Routine";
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
export default function Routine() {
  const { run, notice, busy } = useTask(),
    [rows, set] = useState<Recommendation[]>(),
    [msg, say] = useState("");
  return (
    <Desk title="A simple routine">
      <div className="split">
        <article className="panel">
          <h2>Morning</h2>Cleanse → Moisturize → Sunscreen
        </article>
        <article className="panel">
          <h2>Evening</h2>Cleanse → Moisturize
        </article>
      </div>
      <a href="https://www.aad.org/public/everyday-care/skin-care-basics/care/apply-skin-care-certain-order">
        Source · American Academy of Dermatology
      </a>
      <p>
        Match demonstration products using{" "}
        <Link href="/profile">your profile</Link>. Always check the full label
        for allergies.
      </p>
      <button
        disabled={busy}
        onClick={() => run(async () => set(await api.getRecommendations()))}
      >
        Match demo products
      </button>
      {notice}
      <RoutineBuilder />
      <p>{msg}</p>
      {rows?.length === 0 && "No matches within these filters."}
      {rows?.map((r) => (
        <article key={r.id} className="panel">
          <span className="kicker">Demo · {r.routine_step}</span>
          <h2>{r.product?.name}</h2>
          {r.rationale}
          <p>{r.product?.ingredients.join(", ")}</p>
          <div className="row">
            {[true, false].map((b) => (
              <button
                key={String(b)}
                disabled={busy}
                onClick={() =>
                  run(async () => {
                    await api.submitRecommendationFeedback(r.id, b);
                    say("Feedback recorded for " + r.product?.name);
                  })
                }
              >
                {b ? "Helpful" : "Skip"}
              </button>
            ))}
          </div>
        </article>
      ))}
    </Desk>
  );
}
