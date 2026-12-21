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
type Row = {
  name: string;
  matches: string[];
  source?: string;
  function: string;
};
export default function Ingredients() {
  const [label, type] = useState(""),
    [allergy, change] = useState(""),
    [rows, set] = useState<Row[]>([]),
    { run, notice, busy } = useTask();
  return (
    <Desk title="Inside the label">
      <p>
        Aliases, concentration and interactions may be missed. No match does not
        establish safety.
      </p>
      <form
        className="panel"
        onSubmit={(e) => {
          e.preventDefault();
          run(async () =>
            set(
              await api.request<Row[]>("/products/ingredients/check", {
                method: "POST",
                body: JSON.stringify({ label, allergies: list(allergy) }),
              }),
            ),
          );
        }}
      >
        <label>
          Ingredients, separated by commas
          <textarea
            required
            value={label}
            onChange={(e) => type(e.target.value)}
          />
        </label>
        <label>
          Declared allergies
          <input value={allergy} onChange={(e) => change(e.target.value)} />
        </label>
        <button disabled={busy}>Check label</button>
      </form>
      {notice}
      {rows.map((r, i) => (
        <article className="panel" key={i}>
          <b>{r.name}</b>
          {r.matches.length > 0 && (
            <p role="alert">Declared match · {r.matches.join(", ")}</p>
          )}
          <p>{r.function}</p>
          {r.source && <a href={r.source}>Read source ↗</a>}
        </article>
      ))}
    </Desk>
  );
}
