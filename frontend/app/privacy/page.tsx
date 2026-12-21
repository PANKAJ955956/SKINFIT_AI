"use client";
import { useState, useEffect, useCallback } from "react";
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
export default function Privacy() {
  const { run, busy, notice } = useTask(),
    [prefs, set] = useState<Record<string, boolean>>({}),
    [events, activity] = useState<
      { at: string; action: string; duration_ms?: number }[]
    >([]),
    [msg, say] = useState("");
  const load = useCallback(async () => {
    activity(await api.request<typeof events>("/me/events"));
    set(await api.request<Record<string, boolean>>("/users/consent"));
  }, []);
  useEffect(() => {
    run(load);
  }, [run, load]);
  return (
    <Desk title="Privacy & consent">
      {notice}
      <div className="panel">
        <p>
          Reports and signed-in chats stay in your account. Annotations are
          returned once. Turning storage off affects future scans only.
        </p>
        {[
          ["processing", "Process photos on the SkinFit server"],
          [
            "retention",
            "Keep future skin originals in private storage until deletion",
          ],
          ["profile", "Allow Copilot to read my profile, journal and reports"],
        ].map(([k, n]) => (
          <label key={k}>
            <input
              type="checkbox"
              checked={!!prefs[k]}
              disabled={busy || !(k in prefs)}
              onChange={() =>
                run(async () => {
                  await api.request("/users/consent", {
                    method: "POST",
                    body: JSON.stringify({
                      consent_type: k + ":v2",
                      is_granted: !prefs[k],
                    }),
                  });
                  await load();
                })
              }
            />
            {n}
          </label>
        ))}
      </div>
      <div className="row">
        <button
          disabled={busy}
          onClick={() =>
            confirm("Permanently delete all saved photos?") &&
            run(async () => say((await api.deleteAccountImages()).message))
          }
        >
          Delete photos
        </button>
        <button
          disabled={busy}
          onClick={() =>
            confirm(
              "Permanently delete your account, chats, records and saved photos?",
            ) &&
            run(async () => {
              await api.request("/account", { method: "DELETE" });
              api.logout();
              location.replace("/");
            })
          }
        >
          Delete account
        </button>
      </div>
      <p>{msg}</p>
      <details className="panel">
        <summary>Recent consent and Copilot activity</summary>
        {events.map((event, i) => (
          <p key={i}>
            {new Date(event.at).toLocaleString()} · {event.action}{" "}
            {event.duration_ms != null ? event.duration_ms + " ms" : ""}
          </p>
        ))}
        {!events.length && "No activity yet."}
      </details>
    </Desk>
  );
}
