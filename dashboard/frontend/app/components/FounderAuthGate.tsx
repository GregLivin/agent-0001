"use client";

import { useCallback, useEffect, useState, type FormEvent, type ReactNode } from "react";

const API = process.env.NEXT_PUBLIC_AGENT_API_URL ?? "http://localhost:8000";

export default function FounderAuthGate({ children }: { children: ReactNode }) {
  const [checking, setChecking] = useState(true);
  const [authenticated, setAuthenticated] = useState(false);
  const [passwordlessLocal, setPasswordlessLocal] = useState(false);
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const checkSession = useCallback(async () => {
    setChecking(true);
    try {
      const response = await fetch(`${API}/api/auth/session`, {
        credentials: "include",
        cache: "no-store",
      });
      if (!response.ok) throw new Error("Session check failed.");
      const result = await response.json();
      setAuthenticated(result.authenticated === true);
      setPasswordlessLocal(result.passwordless_local === true);
      setError("");
    } catch {
      setAuthenticated(false);
      setPasswordlessLocal(false);
      setError("Cannot reach Buddy's local API. Start the backend when authorized.");
    } finally {
      setChecking(false);
    }
  }, []);

  useEffect(() => {
    void checkSession();
  }, [checkSession]);

  async function handleLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!password || busy) return;
    setBusy(true);
    setError("");
    try {
      const response = await fetch(`${API}/api/auth/login`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ password }),
      });
      if (!response.ok) {
        if (response.status === 401) throw new Error("Incorrect founder password.");
        throw new Error(`Login failed (HTTP ${response.status}).`);
      }
      setPassword("");
      await checkSession();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleLogout() {
    setBusy(true);
    try {
      await fetch(`${API}/api/auth/logout`, {
        method: "POST",
        credentials: "include",
      });
    } finally {
      setAuthenticated(false);
      setPassword("");
      setBusy(false);
    }
  }

  const pageStyle = {
    minHeight: "100vh",
    background: "#080d18",
    color: "#e8edf7",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    padding: 24,
    fontFamily: "Arial, sans-serif",
  } as const;

  if (checking) {
    return <main style={pageStyle}><p>Verifying founder session...</p></main>;
  }

  if (!authenticated) {
    return (
      <main style={pageStyle}>
        <section style={{
          width: "100%",
          maxWidth: 420,
          padding: 32,
          border: "1px solid #26344b",
          borderRadius: 18,
          background: "#101a2b",
        }}>
          <div style={{ fontSize: 12, letterSpacing: 3, color: "#8ea6c9" }}>
            AGENT-0001
          </div>
          <h1 style={{ fontSize: 28 }}>Founder Access</h1>
          <p style={{ color: "#aab6ca", fontSize: 14 }}>
            Authenticate to access Buddy HQ and Messenger.
          </p>
          <form onSubmit={handleLogin}>
            <label htmlFor="founder-password">Founder password</label>
            <input
              id="founder-password"
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              style={{
                display: "block",
                boxSizing: "border-box",
                width: "100%",
                padding: 13,
                marginTop: 8,
                borderRadius: 9,
                background: "#080f1d",
                border: "1px solid #344661",
                color: "white",
                fontSize: 16,
              }}
            />
            {error && <p role="alert" style={{ color: "#ff9b9b" }}>{error}</p>}
            <button
              type="submit"
              disabled={busy || !password}
              style={{
                width: "100%",
                padding: 13,
                marginTop: 18,
                border: 0,
                borderRadius: 9,
                background: "#3277dc",
                color: "white",
                fontWeight: 700,
              }}
            >
              {busy ? "Signing in..." : "Unlock Buddy HQ"}
            </button>
          </form>
        </section>
      </main>
    );
  }

  return (
    <>
      {children}
      {!passwordlessLocal && <button
        type="button"
        onClick={handleLogout}
        disabled={busy}
        style={{
          position: "fixed",
          zIndex: 10000,
          top: 12,
          right: 14,
          padding: "8px 12px",
          border: "1px solid #40516b",
          borderRadius: 8,
          background: "#101a2b",
          color: "#dce7f8",
        }}
      >
        {busy ? "Signing out..." : "Founder logout"}
      </button>}
    </>
  );
}
