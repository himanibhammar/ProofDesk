"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { Layers } from "lucide-react";
import { errorMessage, signIn } from "../lib/api";
import { useUsername } from "../lib/auth";

const field =
  "mt-1 w-full rounded-md border border-ink/25 bg-white px-3 py-2 focus-visible:border-accent-ink focus-visible:outline-2 focus-visible:outline-accent-ink";

/** The sign-up and sign-in pages: the same form with different words. */
export default function AuthForm({ mode }: { mode: "register" | "login" }) {
  const creating = mode === "register";
  const router = useRouter();
  const signedInAs = useUsername();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  // Someone already signed in has no use for this form.
  useEffect(() => {
    if (signedInAs) router.replace("/app");
  }, [signedInAs, router]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await signIn(mode, username.trim(), password);
      router.replace("/app");
    } catch (caught) {
      setError(errorMessage(caught));
      setBusy(false);
    }
  }

  return (
    <div className="min-h-svh bg-paper px-5 py-4 text-ink">
      <header className="mx-auto max-w-5xl">
        <Link href="/" className="inline-flex items-center gap-2 font-semibold">
          <span className="grid size-8 place-items-center rounded-md bg-ink text-paper">
            <Layers aria-hidden className="size-4" />
          </span>
          ProofDesk
        </Link>
      </header>

      <main className="mx-auto mt-12 max-w-sm">
        <h1 className="font-serif text-4xl">{creating ? "Create your account" : "Sign in"}</h1>
        <form
          onSubmit={submit}
          className="mt-6 space-y-4 rounded-xl border border-ink/15 bg-white p-6 shadow-[0_20px_50px_-20px_rgb(18_33_59/0.35)]"
        >
          <label className="block text-sm font-medium">
            Username
            <input
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              name="username"
              autoComplete="username"
              required
              minLength={creating ? 3 : undefined}
              maxLength={32}
              className={field}
            />
          </label>
          <label className="block text-sm font-medium">
            Password
            <input
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              type="password"
              name="password"
              autoComplete={creating ? "new-password" : "current-password"}
              required
              minLength={creating ? 8 : undefined}
              maxLength={128}
              className={field}
            />
          </label>
          {creating && (
            <p className="text-xs text-muted-foreground">
              At least 8 characters. There is no password reset, so keep it somewhere safe.
            </p>
          )}
          {error && (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          )}
          <button
            type="submit"
            disabled={busy}
            className="w-full cursor-pointer rounded-md bg-accent-ink px-4 py-2.5 font-medium text-white hover:bg-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-ink disabled:opacity-60"
          >
            {busy ? "Please wait…" : creating ? "Sign up" : "Sign in"}
          </button>
        </form>
        <p className="mt-4 text-sm">
          {creating ? "Already have an account? " : "New here? "}
          <Link href={creating ? "/signin" : "/signup"} className="font-medium text-accent-ink underline">
            {creating ? "Sign in" : "Create an account"}
          </Link>
        </p>
      </main>
    </div>
  );
}
