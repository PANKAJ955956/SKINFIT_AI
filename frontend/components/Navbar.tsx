"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState, useEffect } from "react";
import { Flower2, Menu, X } from "lucide-react";
import { api } from "@/services/api";
export const links = [
  ["dashboard", "Today"],
  ["skin-analysis", "Skin scan"],
  ["body-analysis", "Posture"],
  ["recommendations", "Routine"],
  ["wellness", "Wellness"],
  ["ingredients", "Ingredients"],
  ["marketplace", "Explore"],
  ["assistant", "Copilot"],
  ["progress", "Journal"],
  ["profile", "Profile"],
  ["privacy", "Privacy"],
];
export function Navbar() {
  const path = usePathname(),
    router = useRouter(),
    [open, set] = useState(false),
    [signed, login] = useState(false);
  useEffect(() => {
    login(!!api.getToken());
    set(false);
  }, [path]);
  return (
    <header>
      <nav>
        <Link href="/" className="logo">
          <Flower2 size={30} />
          SkinFit <small>AI</small>
        </Link>
        <div className="wide">
          {links.slice(1, 8).map(([k, n]) => (
            <Link
              aria-current={path === "/" + k ? "page" : undefined}
              key={k}
              href={"/" + k}
            >
              {n}
            </Link>
          ))}
        </div>
        <Link className="pill" href={signed ? "/dashboard" : "/login"}>
          {signed ? "My space" : "Sign in"}
        </Link>
        <button
          aria-label="Menu"
          aria-expanded={open}
          onClick={() => set(!open)}
        >
          {open ? <X /> : <Menu />}
        </button>
      </nav>
      {open && (
        <div className="drawer" onClick={() => set(false)}>
          {links.map(([k, n]) => (
            <Link key={k} href={"/" + k}>
              {n}
            </Link>
          ))}
          {signed && (
            <button
              onClick={() => {
                api.logout();
                login(false);
                router.replace("/");
              }}
            >
              Sign out
            </button>
          )}
        </div>
      )}
    </header>
  );
}
