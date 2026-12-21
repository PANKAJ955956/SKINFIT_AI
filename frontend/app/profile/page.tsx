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
export default function Profile() {
  const { run, busy, notice } = useTask(),
    [p, set] = useState<UserProfile>(),
    [saved, done] = useState(false);
  useEffect(() => {
    run(async () => set((await api.getMe()).profile));
  }, [run]);
  return (
    <Desk title="What works for you?">
      {notice}
      {p && (
        <form
          className="panel"
          onChange={() => done(false)}
          onSubmit={(e) => {
            e.preventDefault();
            const d = new FormData(e.currentTarget),
              get = (k: string) => String(d.get(k) || "");
            run(async () => {
              set(
                await api.updateProfile({
                  age: +get("age") || undefined,
                  height_cm: +get("height_cm") || undefined,
                  weight_kg: +get("weight_kg") || undefined,
                  self_reported_skin_type: get("skin"),
                  known_allergies: list(get("known_allergies")),
                  skin_concerns: list(get("skin_concerns")),
                  dietary_preferences: list(get("dietary_preferences")),
                  care_preferences: {
                    climate: get("climate"),
                    routine: get("routine"),
                    preferences: get("preferences"),
                    preferred_ingredients: list(get("preferred_ingredients")),
                    sensitivities: list(get("sensitivities")),
                  },
                  budget_tier: get("budget"),
                }),
              );
              done(true);
            });
          }}
        >
          <h2>How does your skin feel after washing?</h2>
          <label>
            Skin type
            <select name="skin" defaultValue={p.self_reported_skin_type}>
              {[
                "unknown",
                "combination",
                "oily",
                "dry",
                "sensitive",
                "normal",
              ].map((k) => (
                <option key={k}>{k}</option>
              ))}
            </select>
          </label>
          {(
            ["skin_concerns", "known_allergies", "dietary_preferences"] as const
          ).map((k) => (
            <label key={k}>
              {k.replaceAll("_", " ")} · separate with commas
              <input name={k} defaultValue={p[k].join(", ")} />
            </label>
          ))}
          <label>
            Demo budget
            <select name="budget" defaultValue={p.budget_tier}>
              <option value="budget">Up to $20</option>
              <option value="moderate">Up to $40</option>
              <option value="premium">Any</option>
            </select>
          </label>
          {(
            [
              "preferred_ingredients",
              "sensitivities",
              "climate",
              "routine",
              "preferences",
            ] as const
          ).map((key, i) => (
            <label key={key}>
              {
                [
                  "Which ingredients do you prefer?",
                  "Any sensitivities to avoid?",
                  "What is the climate like where you live?",
                  "What do you use now?",
                  "Any other product preferences?",
                ][i]
              }
              <input
                name={key}
                defaultValue={String(p.care_preferences?.[key] ?? "")}
              />
            </label>
          ))}
          <div className="cards">
            {(["age", "height_cm", "weight_kg"] as const).map((k) => (
              <label key={k}>
                {k.replace("_", " ")}
                <input
                  name={k}
                  type="number"
                  step={k === "age" ? 1 : 0.1}
                  defaultValue={p[k] ?? ""}
                />
              </label>
            ))}
          </div>
          <div className="row">
            <button disabled={busy}>Save profile</button>
            <Link href="/privacy">Privacy settings</Link>
            {saved && (
              <Link href="/recommendations">Saved · See routine →</Link>
            )}
          </div>
        </form>
      )}
    </Desk>
  );
}
