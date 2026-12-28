"use client";
import { useEffect, useState } from "react";
import { apiBase, get, type Session } from "../lib/api";

export default function Account() {
  const [session, setSession] = useState<Session | null>(null);
  useEffect(() => {
    get<Session>("/api/v1/session/")
      .then(setSession)
      .catch(() => setSession(null));
  }, []);
  if (!session?.username)
    return (
      <a className="signin" href={`${apiBase}/accounts/login/`}>
        Sign in
      </a>
    );
  return (
    <form
      className="account"
      method="post"
      action={`${apiBase}/accounts/logout/`}
    >
      <input
        type="hidden"
        name="csrfmiddlewaretoken"
        value={session.csrf_token}
      />
      <span>{session.username}</span>
      <button>Sign out</button>
    </form>
  );
}
