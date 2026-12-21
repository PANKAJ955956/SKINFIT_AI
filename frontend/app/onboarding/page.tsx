"use client";
import Profile from "../profile/page";
import { useState } from "react";
import { Desk } from "@/components/Desk";
import { api } from "@/services/api";
export default function Start() {
  const [step, next] = useState(-1),
    [values, save] = useState<string[]>([]),
    [error, fail] = useState("");
  const questions = [
    "How does your skin feel after washing?",
    "Which concerns would you like to focus on?",
    "Any allergies to exclude?",
    "Which ingredients do you prefer?",
    "Which climate do you live in?",
  ];
  if (step === -1)
    return (
      <>
        <div className="desk">
          <button onClick={() => next(0)}>
            Guide me one question at a time
          </button>
        </div>
        <Profile />
      </>
    );
  const list = (s: string) =>
    s
      .split(",")
      .map((x) => x.trim().toLowerCase())
      .filter(Boolean);
  return (
    <Desk title="Let’s get to know your skin">
      <button onClick={() => next(-1)}>Use full profile instead</button>
      {values.map((x, i) => (
        <p key={i}>
          {questions[i]} <strong>{x || "Skipped"}</strong>
        </p>
      ))}
      {step < questions.length ? (
        <form
          className="panel"
          key={step}
          onSubmit={(e) => {
            e.preventDefault();
            const val = String(
              new FormData(e.currentTarget).get("answer") || "",
            );
            save([...values, val]);
            next(step + 1);
          }}
        >
          <label>
            {questions[step]}
            {step === 0 ? (
              <select name="answer">
                {[
                  "unknown",
                  "dry",
                  "oily",
                  "normal",
                  "sensitive",
                  "combination",
                ].map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
            ) : (
              <input
                name="answer"
                maxLength={80}
                placeholder="Separate items with commas, or leave blank"
              />
            )}
          </label>
          <button>Continue</button>
        </form>
      ) : (
        <button
          onClick={async () => {
            try {
              const p = (await api.getMe()).profile;
              await api.updateProfile({
                self_reported_skin_type: values[0],
                skin_concerns: values[1] ? list(values[1]) : p?.skin_concerns,
                known_allergies: values[2]
                  ? list(values[2])
                  : p?.known_allergies,
                care_preferences: {
                  preferences: "",
                  routine: "",
                  sensitivities: [],
                  ...p?.care_preferences,
                  preferred_ingredients: values[3]
                    ? list(values[3])
                    : (p?.care_preferences?.preferred_ingredients ?? []),
                  climate: values[4] || p?.care_preferences?.climate || "",
                },
              });
              next(-1);
            } catch {
              fail("Unable to save. Please sign in and retry.");
            }
          }}
        >
          Confirm and save answers
        </button>
      )}
      {step > 0 && (
        <button
          onClick={() => {
            save(values.slice(0, -1));
            next(step - 1);
          }}
        >
          Back
        </button>
      )}
      {error && <p role="alert">{error}</p>}
    </Desk>
  );
}
