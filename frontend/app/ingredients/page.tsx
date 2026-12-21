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
  category: string;
  caution?: string;
  caution_source?: string;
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
      <details className="panel">
        <summary>Read an English label from a photo</summary>
        <p>
          OCR runs on this device. Check the text before submitting. Use a clear
          crop of the label only.
        </p>
        <label>
          Label photo
          <input
            type="file"
            disabled={busy}
            accept="image/jpeg,image/png,image/webp"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (!file) return;
              run(async () => {
                if (file.size > 8 * 1024 * 1024)
                  throw Error("Choose an image under 8 MB.");
                const image = await createImageBitmap(file);
                const pixels = image.width * image.height;
                image.close();
                if (pixels > 12000000)
                  throw Error("Crop the image to 12 megapixels or less.");
                const { createWorker } = await import("tesseract.js");
                const path = location.origin + "/ocr/";
                const worker = await createWorker("eng", 1, {
                  workerPath: path + "worker.min.js",
                  corePath: path + "tesseract-core-lstm.wasm.js",
                  langPath: path.slice(0, -1),
                  workerBlobURL: false,
                });
                try {
                  const { data } = await worker.recognize(file);
                  if (!data.text.trim())
                    throw Error("No readable text found. Try another crop.");
                  type(data.text.trim());
                  set([]);
                } finally {
                  await worker.terminate();
                }
              });
            }}
          />
        </label>
      </details>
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
          <p>
            {r.category} · {r.function}
          </p>
          {r.caution && (
            <p role="alert">
              {r.caution} <a href={r.caution_source}>Compatibility source</a>
            </p>
          )}
          {r.source && <a href={r.source}>Read source ↗</a>}
        </article>
      ))}
    </Desk>
  );
}
