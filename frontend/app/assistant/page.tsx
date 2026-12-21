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
export default function Assistant() {
  const [locale, choose] = useState("auto");
  const [messages, set] = useState<ChatMessage[]>([]),
    [id, save] = useState<string>(),
    [text, type] = useState(""),
    [external, allow] = useState(false),
    { busy, notice, run } = useTask();
  return (
    <Desk title="Ask SkinFit">
      <p>
        Ask in English, Hindi or Hinglish. Signed-in conversations are saved.{" "}
        <Link href="/privacy">Manage profile access</Link>
      </p>
      <div className="row">
        {[
          "Morning routine",
          "सनस्क्रीन कैसे चुनें?",
          "My latest scan",
          "My progress",
        ].map((s) => (
          <button key={s} onClick={() => type(s)}>
            {s}
          </button>
        ))}
      </div>
      <div aria-live="polite">
        {messages.map((m, i) => (
          <div className="panel" key={i}>
            <span className="kicker">{m.role}</span>
            <p>{m.content}</p>
            {m.citations?.map((c, j) => (
              <a key={j} href={c.source} rel="noreferrer" target="_blank">
                Source {j + 1} ↗{" "}
              </a>
            ))}
          </div>
        ))}
      </div>
      {notice}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          run(async () => {
            const r = await api.request<{
              conversation_id: string;
              message: ChatMessage;
            }>("/assistant/chat", {
              method: "POST",
              body: JSON.stringify({
                message: text,
                conversation_id: id,
                external_text: external,
                language: locale,
              }),
            });
            if (r.conversation_id !== "guest-session") save(r.conversation_id);
            set([...messages, { role: "user", content: text }, r.message]);
            type("");
            allow(false);
          });
        }}
      >
        <label>
          Response language
          <select value={locale} onChange={(e) => choose(e.target.value)}>
            <option value="auto">Match my question</option>
            <option value="en">English</option>
            <option value="hi">हिन्दी</option>
            <option value="hinglish">Hinglish</option>
          </select>
        </label>
        <label>
          Your question
          <textarea
            required
            maxLength={1500}
            value={text}
            onChange={(e) => type(e.target.value)}
          />
        </label>
        <label>
          <input
            type="checkbox"
            checked={external}
            onChange={(e) => allow(e.target.checked)}
          />
          Allow the configured AI provider to rank sources using this question
          only. Leave out personal details.
        </label>
        <button disabled={busy}>Send</button>
      </form>
    </Desk>
  );
}
