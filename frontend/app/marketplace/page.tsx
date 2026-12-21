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
type Note = {
  product_id: string;
  saved: boolean;
  rating?: number;
  review: string;
};
export default function Shop() {
  const { run, notice } = useTask(),
    [products, set] = useState<Product[]>([]),
    [q, type] = useState(""),
    [max, budget] = useState(""),
    [chosen, pick] = useState<string[]>([]),
    [notes, save] = useState<Note[]>([]),
    [sort, order] = useState("low"),
    [category, choose] = useState(""),
    [message, say] = useState(""),
    [only, filter] = useState(false);
  useEffect(() => {
    run(async () => {
      set(await api.getProducts());
      if (api.getToken()) save(await api.request<Note[]>("/me/products"));
    });
  }, [run]);
  const saved = notes.filter((n) => n.saved).map((n) => n.product_id);
  function card(p: Product) {
    const note = notes.find((n) => n.product_id === p.id) ?? {
      product_id: p.id,
      saved: false,
      review: "",
      rating: undefined,
    };
    function update(change: Partial<Note>) {
      run(async () => {
        const result = await api.request<Note>("/me/products/" + p.id, {
          method: "PUT",
          body: JSON.stringify({ ...note, ...change }),
        });
        save((old) => [...old.filter((n) => n.product_id !== p.id), result]);
        say("Saved · " + p.name);
      });
    }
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
          disabled={!api.getToken()}
          onClick={() => update({ saved: !note.saved })}
        >
          {saved.includes(p.id) ? "Remove from wishlist" : "Save to wishlist"}
        </button>
        {api.getToken() ? (
          <details key={note.review + note.rating}>
            <summary>
              Private review {note.rating ? note.rating + "/5" : ""}
            </summary>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const d = new FormData(e.currentTarget);
                update({
                  rating: Number(d.get("rating")),
                  review: String(d.get("review")),
                });
              }}
            >
              <label>
                Rating
                <select name="rating" defaultValue={note.rating ?? 5}>
                  {[1, 2, 3, 4, 5].map((n) => (
                    <option key={n}>{n}</option>
                  ))}
                </select>
              </label>
              <label>
                My experience
                <textarea
                  name="review"
                  defaultValue={note.review}
                  maxLength={1000}
                />
              </label>
              <button>Save review</button>
            </form>
          </details>
        ) : (
          <Link href="/login">Sign in to save favourites</Link>
        )}
      </article>
    );
  }
  function toggle(a: string[], id: string) {
    return a.includes(id) ? a.filter((k) => k !== id) : [...a, id];
  }
  const results = products
    .filter(
      (p) =>
        (!category || category === p.subcategory) &&
        (!only || saved.includes(p.id)) &&
        (!max || p.price <= +max) &&
        [p.name, p.brand, p.category, p.subcategory, ...p.ingredients]
          .join(" ")
          .toLowerCase()
          .includes(q.toLowerCase()),
    )
    .sort((a, b) =>
      sort === "name"
        ? a.name.localeCompare(b.name)
        : (sort === "high" ? -1 : 1) * (a.price - b.price),
    );
  return (
    <Desk title="Explore the collection">
      <p>Demonstration products and prices in USD. No live offers.</p>
      {notice}
      <p role="status">{message}</p>
      <div className="split">
        <label>
          Category
          <select onChange={(e) => choose(e.target.value)}>
            <option value="">All</option>
            {Array.from(new Set(products.map((p) => p.subcategory))).map(
              (c) => (
                <option key={c}>{c}</option>
              ),
            )}
          </select>
        </label>
        <label>
          Sort
          <select onChange={(e) => order(e.target.value)}>
            <option value="low">Price · low first</option>
            <option value="high">Price · high first</option>
            <option value="name">Name</option>
          </select>
        </label>
      </div>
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
        My wishlist only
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
