"use client";

import { useRouter } from "next/navigation";
import { Fragment, ReactNode, useEffect } from "react";
import { useUsername } from "../lib/auth";

/** Only signed-in visitors see the chat. The backend checks the token on every request too. */
export default function SignedInOnly({ children }: { children: ReactNode }) {
  const username = useUsername();
  const router = useRouter();

  useEffect(() => {
    if (username === null) router.replace("/signin");
  }, [username, router]);

  if (!username) return null;
  // A different user starts with a fresh page: no key, chat or documents carried over.
  return <Fragment key={username}>{children}</Fragment>;
}
