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
export default function Wellness() {
  const { run, notice, busy } = useTask(),
    [rows, set] = useState<string[]>([]),
    [ex, show] = useState<Exercise[]>([]);
  useEffect(() => {
    run(async () => show(await api.getExercises()));
  }, [run]);
  return (
    <Desk title="Your wellness week">
      <p>
        Set age, height, weight and dietary preferences in{" "}
        <Link href="/profile">Profile</Link>. Meal ideas without calorie
        targets.
      </p>
      <form
        className="panel"
        onSubmit={(e) => {
          e.preventDefault();
          run(async () =>
            set(
              (
                await api.request<{ days: string[] }>("/wellness/plan", {
                  method: "POST",
                  body: JSON.stringify({ screened: true }),
                })
              ).days,
            ),
          );
        }}
      >
        <label>
          <input required type="checkbox" />I am at least 20, not pregnant or
          breastfeeding, and have no eating disorder risk, food allergies or
          medical dietary restrictions.
        </label>
        <button disabled={busy}>Build weekly menu</button>
      </form>
      {notice}
      {rows.map((x, i) => (
        <p key={i}>
          Day {i + 1} · {x}
        </p>
      ))}
      <h2>Movement library</h2>
      {ex.map((x) => (
        <details key={x.id} className="panel">
          <summary>
            {x.name} · {x.difficulty}
          </summary>
          {x.instructions.map((s) => (
            <p key={s}>{s}</p>
          ))}
        </details>
      ))}
    </Desk>
  );
}
