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
    [history, remember] = useState<{ days: string[]; at: string }[]>([]),
    [rows, set] = useState<string[]>([]),
    [ex, show] = useState<Exercise[]>([]);
  useEffect(() => {
    run(async () => {
      show(await api.getExercises());
      if (api.getToken())
        remember(await api.request<typeof history>("/wellness/history"));
    });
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
      {history.map((plan) => (
        <details className="panel" key={plan.at}>
          <summary>Saved menu · {new Date(plan.at).toLocaleString()}</summary>
          {plan.days.map((day, i) => (
            <p key={i}>
              Day {i + 1} · {day}
            </p>
          ))}
        </details>
      ))}
      <p>
        Drink regularly during the day.{" "}
        <a href="https://www.nhs.uk/live-well/eat-well/food-guidelines-and-food-labels/water-drinks-nutrition/">
          NHS hydration guide
        </a>
      </p>
      <details className="panel">
        <summary>Calculate macros from a food label</summary>
        <p>
          Enter grams per serving from the package. This calculator only adds up
          the selected portions.
        </p>
        <Macros />
      </details>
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

function Macros() {
  const [items, add] = useState<
    { name: string; protein: number; carbs: number; fat: number }[]
  >([]);
  return (
    <>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          const el = e.currentTarget,
            d = new FormData(el),
            portions = Number(d.get("servings"));
          add([
            ...items,
            {
              name: String(d.get("name")),
              protein: portions * Number(d.get("protein")),
              carbs: portions * Number(d.get("carbs")),
              fat: portions * Number(d.get("fat")),
            },
          ]);
          el.reset();
        }}
      >
        <label>
          Food
          <input
            name="name"
            required
            maxLength={70}
            placeholder="Milk, dal, paneer or nuts"
          />
        </label>
        <div className="split">
          {["servings", "protein", "carbs", "fat"].map((k) => (
            <label key={k}>
              {k}
              {k !== "servings" && " (g)"}
              <input
                name={k}
                defaultValue={k === "servings" ? 1 : undefined}
                type="number"
                min={k === "servings" ? 0.01 : 0}
                max={k === "servings" ? 100 : 1000}
                step="0.01"
                required
              />
            </label>
          ))}
        </div>
        <button>Add food</button>
      </form>
      {items.map((item, i) => (
        <p key={i}>
          {item.name}{" "}
          <button onClick={() => add(items.filter((_, j) => j !== i))}>
            Remove
          </button>
        </p>
      ))}
      <p aria-live="polite">
        {(["protein", "carbs", "fat"] as const)
          .map(
            (k) =>
              k +
              " " +
              items.reduce((total, item) => total + item[k], 0).toFixed(1) +
              " g",
          )
          .join(" · ")}
      </p>
    </>
  );
}
