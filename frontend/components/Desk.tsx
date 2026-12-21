"use client";
import Link from "next/link";
import { useState, useCallback } from "react";
export function useTask() {
  const [error, fail] = useState(""),
    [busy, wait] = useState(false);
  const run = useCallback(async (fn: () => Promise<unknown>) => {
    wait(true);
    fail("");
    try {
      await fn();
    } catch (e) {
      fail(e instanceof Error ? e.message : "Please try again");
    } finally {
      wait(false);
    }
  }, []);
  return {
    run,
    busy,
    notice: (
      <>
        {busy && <p role="status">Working…</p>}
        {error && (
          <p role="alert">
            {error} · <Link href="/login">Sign in</Link>
          </p>
        )}
      </>
    ),
  };
}
export function Desk({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <section className="desk">
      <Link className="kicker" href="/dashboard">
        My space
      </Link>
      <h1>{title}</h1>
      {children}
    </section>
  );
}
export function list(s: string) {
  return s
    .split(",")
    .map((x) => x.trim().toLowerCase())
    .filter(Boolean);
}
