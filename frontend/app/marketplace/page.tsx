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
export default function Shop() {
  const { run, notice } = useTask(),
    [products, set] = useState<Product[]>([]),
    [q, type] = useState(""),
    [max, budget] = useState(""),
    [chosen, pick] = useState<string[]>([]),
    [saved, save] = useState<string[]>([]),
    [only, filter] = useState(false);
  useEffect(() => {
    run(async () => set(await api.getProducts()));
    save(JSON.parse(sessionStorage.getItem("demoWishlist") || "[]"));
  }, [run]);
  function card(p: Product) {
    return (
      <article key={p.id} className="panel">
        <span className="kicker">Demo · {p.subcategory}</span>
        <h2>{p.name}</h2>
        <b>
          USD {p.price.toFixed(2)} · {p.brand}
        </b>
        <p>{p.ingredients.join(", ") || "No listed ingredients"}</p>
        <label>
          <input
            type="checkbox"
            checked={chosen.includes(p.id)}
            disabled={chosen.length === 2 && !chosen.includes(p.id)}
            onChange={() => pick(toggle(chosen, p.id))}
          />
          Compare
        </label>
        <button
          onClick={() => {
            const a = toggle(saved, p.id);
            save(a);
            sessionStorage.setItem("demoWishlist", JSON.stringify(a));
          }}
        >
          {saved.includes(p.id) ? "Remove from wishlist" : "Save to wishlist"}
        </button>
      </article>
    );
  }
  function toggle(a: string[], id: string) {
    return a.includes(id) ? a.filter((k) => k !== id) : [...a, id];
  }
  const results = products
    .filter(
      (p) =>
        (!only || saved.includes(p.id)) &&
        (!max || p.price <= +max) &&
        [p.name, p.brand, p.category, p.subcategory, ...p.ingredients]
          .join(" ")
          .toLowerCase()
          .includes(q.toLowerCase()),
    )
    .sort((a, b) => a.price - b.price);
  return (
    <Desk title="Explore the collection">
      <p>
        Demonstration products and prices in USD. Sorted by price. No live
        offers.
      </p>
      {notice}
      <div className="split">
        <label>
          Find a product or ingredient
          <input onChange={(e) => type(e.target.value)} />
        </label>
        <label>
          Maximum price
          <input
            type="number"
            min="0"
            onChange={(e) => budget(e.target.value)}
          />
        </label>
      </div>
      <label>
        <input type="checkbox" onChange={() => filter(!only)} />
        Wishlist only · this tab
      </label>
      {chosen.length === 2 ? (
        <>
          <button onClick={() => pick([])}>Back to collection</button>
          <div className="split">
            {products.filter((p) => chosen.includes(p.id)).map(card)}
          </div>
        </>
      ) : (
        <div className="cards">
          {results.map(card)}
          {!results.length && "No items to show."}
        </div>
      )}
    </Desk>
  );
}
