"use client";

import { useCallback, useEffect, useState } from "react";

type Status = {
  provider_status?: string;
  last_checked?: string | null;
  http_status?: number | null;
  message?: string;
  capabilities?: Record<string, string>;
  prediction_status?: string;
};

type Game = {
  fixture_id: string;
  home_team?: string;
  away_team?: string;
  commence_time?: string;
  is_live?: boolean;
  provider?: string;
  retrieved_at?: string;
  bookmakers?: Array<{
    title?: string;
    key?: string;
    markets?: Array<{
      key?: string;
      last_update?: string | null;
      outcomes?: Array<{
        name?: string;
        price?: number;
        point?: number;
      }>;
    }>;
  }>;
};

type Intelligence = {
  categories?: Array<{ name: string; status: string; reason: string }>;
  model_governance?: Record<string, string>;
};

export default function SportsIntelligencePage() {
  const [status, setStatus] = useState<Status | null>(null);
  const [games, setGames] = useState<Game[]>([]);
  const [intelligence, setIntelligence] = useState<Intelligence | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");

  const load = useCallback(async () => {
    try {
      const [s, g, i] = await Promise.all([
        fetch("/api/sports/status", { credentials: "include" }),
        fetch("/api/sports/games", { credentials: "include" }),
        fetch("/api/sports/intelligence", { credentials: "include" })
      ]);
      if (!s.ok || !g.ok || !i.ok) throw new Error("Could not load NBA module data.");
      const [sv, gv, iv] = await Promise.all([s.json(), g.json(), i.json()]);
      setStatus(sv);
      setGames(Array.isArray(gv.games) ? gv.games : []);
      setIntelligence(iv);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Dashboard request failed.");
    }
  }, []);

  useEffect(() => { void load(); }, [load]);

  async function refreshOdds() {
    setBusy(true);
    setMessage("");
    try {
      const response = await fetch("/api/sports/sync", {
        method: "POST",
        credentials: "include"
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || "Odds refresh failed.");
      setMessage(`OddsLink returned ${result.fixtures_saved} fixtures. Source data saved.`);
      await load();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Odds refresh failed.");
      await load();
    } finally {
      setBusy(false);
    }
  }

  return (
    <main style={{ padding: 28, maxWidth: 1200, margin: "0 auto", color: "var(--foreground, inherit)" }}>
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 16, flexWrap: "wrap" }}>
        <div>
          <p style={{ opacity: 0.65, letterSpacing: 2, fontSize: 12 }}>BUDDY INTELLIGENCE</p>
          <h1 style={{ fontSize: 30, fontWeight: 700 }}>NBA Sports Intelligence</h1>
          <p style={{ opacity: 0.7 }}>NBA research, source data, model validation and prediction governance.</p>
        </div>
        <button onClick={refreshOdds} disabled={busy} style={{ padding: "12px 18px", borderRadius: 8, cursor: busy ? "wait" : "pointer" }}>
          {busy ? "Refreshing..." : "Refresh NBA Odds"}
        </button>
      </header>

      {message && <p role="status" style={{ marginTop: 18 }}>{message}</p>}

      <section style={{ marginTop: 26, padding: 20, border: "1px solid var(--border, #555)", borderRadius: 12 }}>
        <h2 style={{ fontSize: 18, fontWeight: 650 }}>Provider health</h2>
        <p>OddsLink: <strong>{status?.provider_status || "Loading..."}</strong></p>
        <p style={{ opacity: 0.75 }}>{status?.message || "Checking module status..."}</p>
        <p style={{ fontSize: 13, opacity: 0.65 }}>
          Last check: {status?.last_checked ? new Date(status.last_checked).toLocaleString() : "Not checked"}
          {status?.http_status ? ` · HTTP ${status.http_status}` : ""}
        </p>
        <p style={{ fontSize: 13, opacity: 0.7 }}>
          Free-plan scope: pre-game odds and scores. In-play odds and player props depend on the OddsLink subscription.
        </p>
      </section>

      <section style={{ marginTop: 26 }}>
        <h2 style={{ fontSize: 20, fontWeight: 650 }}>AI / ML research programs</h2>
        <p style={{ opacity: 0.7, marginBottom: 12 }}>No prediction is published until the required source data, training and validation gates pass.</p>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(230px, 1fr))", gap: 12 }}>
          {(intelligence?.categories || []).map((item) => (
            <article key={item.name} style={{ padding: 18, border: "1px solid var(--border, #555)", borderRadius: 10 }}>
              <p style={{ fontSize: 12, opacity: 0.65 }}>{item.status}</p>
              <h3 style={{ fontWeight: 650, margin: "8px 0" }}>{item.name}</h3>
              <p style={{ fontSize: 13, opacity: 0.7 }}>{item.reason}</p>
            </article>
          ))}
        </div>
      </section>

      <section style={{ marginTop: 28 }}>
        <h2 style={{ fontSize: 20, fontWeight: 650 }}>NBA fixtures and odds source records</h2>
        <p style={{ opacity: 0.7, marginBottom: 12 }}>Stored provider records only. No generated games, prices or scores.</p>
        {games.length === 0 ? (
          <p style={{ padding: 20, border: "1px dashed var(--border, #777)", borderRadius: 10, opacity: 0.7 }}>
            No NBA fixture records have been retrieved yet. Use Refresh NBA Odds to request current pre-game data.
          </p>
        ) : games.map((game) => (
          <article key={game.fixture_id} style={{ padding: 16, marginBottom: 10, border: "1px solid var(--border, #555)", borderRadius: 10 }}>
            <strong>{game.away_team || "Away team"} @ {game.home_team || "Home team"}</strong>
            <p style={{ fontSize: 13, opacity: 0.7 }}>
              {game.commence_time ? new Date(game.commence_time).toLocaleString() : "Schedule time unavailable"}
              {game.is_live ? " · Provider marks live" : ""}
              {" · "}{game.provider} · Retrieved {game.retrieved_at ? new Date(game.retrieved_at).toLocaleString() : "time unavailable"}
            </p>
            {(game.bookmakers || []).map((book, index) => (
              <div key={`${book.key || book.title || "book"}-${index}`} style={{ marginTop: 10 }}>
                <strong style={{ fontSize: 13 }}>{book.title || book.key || "Bookmaker"}</strong>
                {(book.markets || []).map((market, marketIndex) => (
                  <div key={`${market.key || "market"}-${marketIndex}`} style={{ fontSize: 13, marginTop: 5 }}>
                    <span>{market.key || "Market"}: </span>
                    {(market.outcomes || []).map((outcome, outcomeIndex) => (
                      <span key={`${outcome.name || "outcome"}-${outcomeIndex}`} style={{ marginRight: 12 }}>
                        {outcome.name || "Outcome"} {typeof outcome.price === "number" ? outcome.price : "Price unavailable"}
                        {typeof outcome.point === "number" ? ` (${outcome.point})` : ""}
                      </span>
                    ))}
                    <span style={{ opacity: 0.55 }}> · Price update: {market.last_update || "not supplied by provider"}</span>
                  </div>
                ))}
              </div>
            ))}
          </article>
        ))}
      </section>

      <section style={{ marginTop: 26, padding: 18, border: "1px solid var(--border, #555)", borderRadius: 10 }}>
        <h2 style={{ fontSize: 17, fontWeight: 650 }}>Model governance</h2>
        <p style={{ fontSize: 13, opacity: 0.75 }}>
          Shadow mode only. A new model cannot replace a production model without founder approval.
          This module is for research and predictions only; bet placement and real-money transactions are disabled.
        </p>
        <p style={{ fontSize: 13, opacity: 0.65 }}>{status?.prediction_status || "Prediction status loading..."}</p>
      </section>
    </main>
  );
}
