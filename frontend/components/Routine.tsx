"use client";
import { useState, useEffect } from "react";
import { api } from "@/services/api";
import { useTask } from "./Desk";
import type { Product } from "@/types";
type Plan = { morning: string[]; evening: string[]; notes: string };
export function RoutineBuilder() {
  const { run, busy, notice } = useTask(),
    [items, set] = useState<Product[]>([]),
    [plan, edit] = useState<Plan>({ morning: [], evening: [], notes: "" }),
    [saved, done] = useState(false);
  useEffect(() => {
    if (api.getToken())
      run(async () => {
        const [products, current] = await Promise.all([
          api.getProducts({ category: "skincare" }),
          api.request<Plan | null>("/routine"),
        ]);
        set(products);
        if (current) edit(current);
      });
  }, [run]);
  return (
    <details className="panel">
      <summary>Build a personal AM / PM sequence</summary>
      {notice}
      {!items.length ? (
        "Sign in to build a routine."
      ) : (
        <form
          onChange={() => done(false)}
          onSubmit={(e) => {
            e.preventDefault();
            run(async () => {
              await api.request("/routine", {
                method: "POST",
                body: JSON.stringify(plan),
              });
              done(true);
            });
          }}
        >
          <div className="split">
            {(["morning", "evening"] as const).map((k) => (
              <div key={k}>
                <h2>{k}</h2>
                {plan[k].map((id, i) => (
                  <p key={id}>
                    {i + 1}. {items.find((p) => p.id === id)?.name}{" "}
                    <button
                      type="button"
                      onClick={() => {
                        done(false);
                        edit({ ...plan, [k]: plan[k].filter((x) => x !== id) });
                      }}
                    >
                      Remove
                    </button>
                  </p>
                ))}
                <label>
                  Add next step
                  <select
                    value=""
                    onChange={(e) => {
                      if (e.target.value)
                        edit({ ...plan, [k]: [...plan[k], e.target.value] });
                    }}
                  >
                    <option value="">Choose a demo product</option>
                    {items
                      .filter((p) => !plan[k].includes(p.id))
                      .map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.name}
                        </option>
                      ))}
                  </select>
                </label>
              </div>
            ))}
          </div>
          <label>
            Routine notes
            <textarea
              maxLength={500}
              value={plan.notes}
              onChange={(e) => edit({ ...plan, notes: e.target.value })}
            />
          </label>
          <button disabled={busy}>Save routine</button>
          {saved && <p>Routine saved.</p>}
        </form>
      )}
    </details>
  );
}
