
"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import {
  Activity,
  ArrowDownRight,
  ArrowLeft,
  ArrowUpRight,
  Brain,
  Plus,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Trash2,
  Wifi,
  X,
} from "lucide-react";
import { apiFetch } from "../lib/api";

const API =
  process.env.NEXT_PUBLIC_AGENT_API_URL ?? "http://127.0.0.1:8000";

const DEFAULT_SYMBOLS = ["AAPL", "MSFT", "NVDA", "TSLA", "SPY"];
const REFRESH_INTERVAL = 60_000;
const STALE_AFTER_MS = 15 * 60_000;

type MarketStatus = {
  provider?: string;
  configured?: boolean;
  mode?: string;
  trading_enabled?: boolean;
};

type Quote = {
  provider: string;
  symbol: string;
  currency?: string;
  current_price: number | null;
  change: number | null;
  change_percent: number | null;
  high?: number | null;
  low?: number | null;
  open?: number | null;
  previous_close?: number | null;
  quote_timestamp?: number | null;
  quote_time_utc?: string | null;
  trading_enabled?: boolean;
};

function money(value: number | null | undefined) {
  if (value == null || !Number.isFinite(value)) return "—";

  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
  }).format(value);
}

function percent(value: number | null | undefined) {
  if (value == null || !Number.isFinite(value)) return "—";
  return `${value > 0 ? "+" : ""}${value.toFixed(2)}%`;
}

function quoteAge(timestamp?: number | null) {
  if (!timestamp) return null;
  return Date.now() - timestamp * 1000;
}

function quoteTime(quote: Quote) {
  if (quote.quote_time_utc) {
    const date = new Date(quote.quote_time_utc);

    if (!Number.isNaN(date.getTime())) {
      return date.toLocaleString();
    }
  }

  if (quote.quote_timestamp) {
    return new Date(quote.quote_timestamp * 1000).toLocaleString();
  }

  return "Timestamp unavailable";
}

/**
 * Displays the report's Markdown-like text without requiring
 * an additional frontend package.
 */
function ReportContent({ content }: { content: string }) {
  const lines = content.split(/\r?\n/);

  return (
    <div
      style={{
        color: "#dce6f5",
        fontSize: 14,
        lineHeight: 1.8,
        overflowWrap: "anywhere",
      }}
    >
      {lines.map((line, index) => {
        const trimmed = line.trim();

        if (!trimmed) {
          return <div key={index} style={{ height: 9 }} />;
        }

        if (trimmed.startsWith("### ")) {
          return (
            <h4
              key={index}
              style={{
                color: "#a9c9ff",
                fontSize: 15,
                margin: "15px 0 6px",
              }}
            >
              {trimmed.slice(4)}
            </h4>
          );
        }

        if (trimmed.startsWith("## ")) {
          return (
            <h3
              key={index}
              style={{
                color: "#b8d0ff",
                fontSize: 17,
                margin: "19px 0 7px",
              }}
            >
              {trimmed.slice(3)}
            </h3>
          );
        }

        if (trimmed.startsWith("# ")) {
          return (
            <h2
              key={index}
              style={{
                color: "#ffffff",
                fontSize: 20,
                margin: "20px 0 8px",
              }}
            >
              {trimmed.slice(2)}
            </h2>
          );
        }

        if (/^[-*]\s+/.test(trimmed)) {
          return (
            <div
              key={index}
              style={{
                display: "flex",
                gap: 9,
                paddingLeft: 8,
                margin: "4px 0",
              }}
            >
              <span style={{ color: "#83aeea" }}>•</span>
              <span>{trimmed.replace(/^[-*]\s+/, "")}</span>
            </div>
          );
        }

        if (/^\d+[.)]\s+/.test(trimmed)) {
          return (
            <div
              key={index}
              style={{
                paddingLeft: 9,
                margin: "4px 0",
              }}
            >
              {trimmed}
            </div>
          );
        }

        return (
          <p key={index} style={{ margin: "5px 0" }}>
            {trimmed}
          </p>
        );
      })}
    </div>
  );
}

export default function StockIntelligencePage() {
  const [symbols, setSymbols] = useState(DEFAULT_SYMBOLS);
  const [quotes, setQuotes] = useState<Record<string, Quote>>({});
  const [status, setStatus] = useState<MarketStatus | null>(null);
  const [newSymbol, setNewSymbol] = useState("");
  const [loading, setLoading] = useState(false);
  const [lastRefresh, setLastRefresh] = useState("");
  const [error, setError] = useState("");
  const [ready, setReady] = useState(false);
  const [recommendationLoading, setRecommendationLoading] = useState(false);
  const [recommendationReport, setRecommendationReport] = useState("");

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem("buddy-stock-watchlist");

      if (saved) {
        const parsed: unknown = JSON.parse(saved);

        if (
          Array.isArray(parsed) &&
          parsed.length > 0 &&
          parsed.every(
            (item) =>
              typeof item === "string" &&
              /^[A-Z][A-Z0-9.-]{0,9}$/.test(item)
          )
        ) {
          setSymbols([...new Set(parsed)].slice(0, 30));
        }
      }
    } catch {
      // Keep the built-in watchlist if saved data cannot be read.
    }

    setReady(true);
  }, []);

  useEffect(() => {
    if (ready) {
      window.localStorage.setItem(
        "buddy-stock-watchlist",
        JSON.stringify(symbols)
      );
    }
  }, [symbols, ready]);

  const refreshQuotes = useCallback(async () => {
    if (symbols.length === 0) return;

    setLoading(true);
    setError("");

    try {
      const statusResponse = await apiFetch(
        `${API}/api/market/status`,
        { cache: "no-store" }
      );

      if (!statusResponse.ok) {
        throw new Error(
          `Market status request failed (HTTP ${statusResponse.status}).`
        );
      }

      const statusData: MarketStatus = await statusResponse.json();
      setStatus(statusData);

      if (!statusData.configured) {
        throw new Error("Finnhub is not configured in Buddy's backend.");
      }

      const results = await Promise.all(
        symbols.map(async (symbol) => {
          const response = await apiFetch(
            `${API}/api/market/quote/${encodeURIComponent(symbol)}`,
            { cache: "no-store" }
          );

          if (!response.ok) {
            throw new Error(
              `${symbol}: quote request failed (HTTP ${response.status}).`
            );
          }

          const quote: Quote = await response.json();
          return [symbol, quote] as const;
        })
      );

      setQuotes((previous) => {
        const next = { ...previous };

        for (const [symbol, quote] of results) {
          next[symbol] = quote;
        }

        return next;
      });

      setLastRefresh(new Date().toLocaleTimeString());
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to retrieve market quotes."
      );
    } finally {
      setLoading(false);
    }
  }, [symbols]);

  useEffect(() => {
    if (!ready) return;

    void refreshQuotes();

    const timer = window.setInterval(() => {
      void refreshQuotes();
    }, REFRESH_INTERVAL);

    return () => window.clearInterval(timer);
  }, [ready, refreshQuotes]);

  async function requestRecommendation() {
    if (symbols.length === 0 || recommendationLoading) return;

    setRecommendationLoading(true);
    setError("");
    setRecommendationReport("");

    try {
      const response = await apiFetch(`${API}/api/stocks/recommendation`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ symbols }),
      });

      const data = (await response.json()) as {
        detail?: string;
        assistant_message?: { content?: string };
      };

      if (!response.ok) {
        throw new Error(
          data.detail || "Buddy could not complete the analysis."
        );
      }

      const report = data.assistant_message?.content;

      if (!report) {
        throw new Error("The API returned no recommendation report.");
      }

      setRecommendationReport(report);
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "An unexpected error occurred."
      );
    } finally {
      setRecommendationLoading(false);
    }
  }

  function addSymbol(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const symbol = newSymbol.trim().toUpperCase();

    if (!/^[A-Z][A-Z0-9.-]{0,9}$/.test(symbol)) {
      setError("Enter a valid stock or ETF ticker symbol.");
      return;
    }

    if (symbols.includes(symbol)) {
      setError(`${symbol} is already on your watchlist.`);
      return;
    }

    if (symbols.length >= 30) {
      setError("The watchlist is limited to 30 symbols.");
      return;
    }

    setSymbols((current) => [...current, symbol]);
    setNewSymbol("");
    setError("");
  }

  function removeSymbol(symbol: string) {
    setSymbols((current) => current.filter((item) => item !== symbol));

    setQuotes((current) => {
      const next = { ...current };
      delete next[symbol];
      return next;
    });
  }

  const receivedCount = symbols.filter((symbol) => quotes[symbol]).length;

  const pageStyle = {
    height: "100vh",
    minHeight: 0,
    overflowY: "auto" as const,
    overflowX: "hidden" as const,
    boxSizing: "border-box" as const,
    background: "#080d18",
    color: "#e8edf7",
    padding: "32px",
    fontFamily: "Arial, sans-serif",
  };

  const cardStyle = {
    background: "#101a2b",
    border: "1px solid #26344b",
    borderRadius: 14,
    padding: 20,
  } as const;

  const muted = { color: "#9eacc2" } as const;

  return (
    <main style={pageStyle}>
      <div style={{ maxWidth: 1200, margin: "0 auto", paddingBottom: 30 }}>
        <Link
          href="/"
          style={{
            color: "#9ebbe7",
            textDecoration: "none",
            display: "inline-flex",
            alignItems: "center",
            gap: 8,
            marginBottom: 26,
          }}
        >
          <ArrowLeft size={17} />
          Back to Buddy HQ
        </Link>

        <header
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            flexWrap: "wrap",
            gap: 14,
            marginBottom: 28,
          }}
        >
          <div>
            <p style={{ ...muted, letterSpacing: 3, fontSize: 11 }}>
              AGENT-0001 · BUSINESS & FINANCE
            </p>

            <h1 style={{ fontSize: 32, margin: "8px 0" }}>
              <Brain
                size={29}
                style={{ verticalAlign: "middle", marginRight: 10 }}
              />
              Stock Intelligence
            </h1>

            <p style={muted}>
              Market quotes and watchlist monitoring powered by Finnhub.
            </p>
          </div>

          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              gap: 10,
            }}
          >
            <button
              type="button"
              onClick={() => void refreshQuotes()}
              disabled={loading || symbols.length === 0}
              style={{
                display: "flex",
                alignItems: "center",
                gap: 9,
                padding: "12px 18px",
                border: 0,
                borderRadius: 9,
                background: "#3277dc",
                color: "white",
                fontWeight: 700,
                cursor: loading ? "wait" : "pointer",
                opacity: loading ? 0.65 : 1,
              }}
            >
              <RefreshCw size={17} />
              {loading ? "Refreshing..." : "Refresh Quotes"}
            </button>

            <button
              type="button"
              onClick={() => void requestRecommendation()}
              disabled={
                recommendationLoading || loading || symbols.length === 0
              }
              style={{
                display: "flex",
                alignItems: "center",
                gap: 9,
                padding: "11px 15px",
                borderRadius: 10,
                border: "1px solid #5265a8",
                background: "#263b70",
                color: "#ffffff",
                fontWeight: 700,
                cursor: recommendationLoading ? "wait" : "pointer",
                opacity: recommendationLoading ? 0.65 : 1,
              }}
            >
              <Sparkles size={17} />
              {recommendationLoading
                ? "Buddy is analyzing..."
                : "Request Stock Recommendation"}
            </button>
          </div>
        </header>

        {recommendationLoading && (
          <section
            aria-live="polite"
            style={{
              ...cardStyle,
              marginBottom: 22,
              borderColor: "#5265a8",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
              <RefreshCw size={20} />
              <div>
                <strong>Buddy is analyzing your watchlist.</strong>
                <p style={{ ...muted, fontSize: 13, marginBottom: 0 }}>
                  Gathering quote snapshots and preparing a research report.
                  No trades are being placed.
                </p>
              </div>
            </div>
          </section>
        )}

        {recommendationReport && (
          <section
            aria-label="Buddy stock recommendation report"
            style={{
              marginTop: 20,
              marginBottom: 22,
              padding: 22,
              border: "1px solid #5265a8",
              borderRadius: 14,
              background: "#111c32",
              boxShadow: "0 8px 28px rgba(0,0,0,0.2)",
            }}
          >
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                flexWrap: "wrap",
                gap: 12,
                marginBottom: 14,
              }}
            >
              <h2 style={{ fontSize: 19, margin: 0 }}>
                <Sparkles
                  size={18}
                  style={{
                    verticalAlign: "middle",
                    marginRight: 8,
                    color: "#a9c9ff",
                  }}
                />
                Buddy&apos;s Stock Recommendation
              </h2>

              <button
                type="button"
                onClick={() => setRecommendationReport("")}
                aria-label="Close recommendation report"
                title="Close report"
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 6,
                  padding: "7px 10px",
                  background: "#1a2942",
                  border: "1px solid #34466b",
                  borderRadius: 7,
                  color: "#c5d2e7",
                  cursor: "pointer",
                }}
              >
                <X size={15} />
                Close
              </button>
            </div>

            <div
              style={{
                maxHeight: "65vh",
                minHeight: 120,
                overflowY: "auto",
                overflowX: "hidden",
                padding: "16px 18px",
                background: "#0b1423",
                border: "1px solid #293b58",
                borderRadius: 10,
                scrollbarWidth: "thin",
              }}
            >
              <ReportContent content={recommendationReport} />
            </div>

            <p
              style={{
                ...muted,
                fontSize: 12,
                marginBottom: 0,
                marginTop: 13,
              }}
            >
              Saved in Buddy&apos;s conversations. Research only; no trades
              were placed.
            </p>
          </section>
        )}

        <section
          style={{
            ...cardStyle,
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "space-between",
            gap: 16,
            marginBottom: 22,
          }}
        >
          <div>
            <div style={{ ...muted, fontSize: 12, marginBottom: 7 }}>
              MARKET DATA PROVIDER
            </div>

            <strong style={{ fontSize: 18 }}>
              <Wifi
                size={18}
                color={status?.configured ? "#54d69a" : "#e5ae58"}
                style={{ verticalAlign: "middle", marginRight: 8 }}
              />
              {status?.provider ?? "Finnhub"}
            </strong>

            <div style={{ ...muted, fontSize: 12, marginTop: 7 }}>
              {status?.configured
                ? "API key recognized"
                : "Checking provider configuration"}
            </div>
          </div>

          <div>
            <div style={{ ...muted, fontSize: 12, marginBottom: 7 }}>
              WATCHLIST COVERAGE
            </div>

            <strong style={{ fontSize: 22, fontVariantNumeric: "tabular-nums" }}>
              {receivedCount} / {symbols.length}
            </strong>

            <div style={{ ...muted, fontSize: 12, marginTop: 7 }}>
              Symbols with quotes received
            </div>
          </div>

          <div>
            <div style={{ ...muted, fontSize: 12, marginBottom: 7 }}>
              LAST REFRESH
            </div>

            <strong>{lastRefresh || "Waiting for data"}</strong>

            <div style={{ ...muted, fontSize: 12, marginTop: 7 }}>
              Automatic refresh every 60 seconds
            </div>
          </div>

          <div>
            <div style={{ ...muted, fontSize: 12, marginBottom: 7 }}>
              EXECUTION PERMISSIONS
            </div>

            <strong style={{ color: "#54d69a" }}>
              <ShieldCheck
                size={17}
                style={{ verticalAlign: "middle", marginRight: 6 }}
              />
              Read-only
            </strong>

            <div style={{ ...muted, fontSize: 12, marginTop: 7 }}>
              Trading disabled
            </div>
          </div>
        </section>

        {error && (
          <div
            role="alert"
            style={{
              ...cardStyle,
              borderColor: "#8f4545",
              color: "#ffaaaa",
              marginBottom: 20,
            }}
          >
            {error}
          </div>
        )}

        <section style={{ ...cardStyle, marginBottom: 22 }}>
          <h2 style={{ fontSize: 17, marginTop: 0 }}>Add to watchlist</h2>

          <form
            onSubmit={addSymbol}
            style={{ display: "flex", flexWrap: "wrap", gap: 10 }}
          >
            <input
              value={newSymbol}
              onChange={(event) => setNewSymbol(event.target.value)}
              placeholder="Enter ticker, e.g. AMZN"
              aria-label="Stock ticker symbol"
              maxLength={10}
              style={{
                flex: "1 1 220px",
                minWidth: 0,
                padding: 12,
                background: "#080f1d",
                border: "1px solid #344661",
                borderRadius: 8,
                color: "white",
                fontSize: 15,
              }}
            />

            <button
              type="submit"
              style={{
                display: "flex",
                alignItems: "center",
                gap: 7,
                padding: "11px 17px",
                border: 0,
                borderRadius: 8,
                background: "#245b49",
                color: "white",
                fontWeight: 700,
                cursor: "pointer",
              }}
            >
              <Plus size={17} />
              Add symbol
            </button>
          </form>
        </section>

        <section style={cardStyle}>
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              flexWrap: "wrap",
              gap: 12,
              marginBottom: 18,
            }}
          >
            <h2 style={{ fontSize: 19, margin: 0 }}>Market watchlist</h2>

            <span style={{ ...muted, fontSize: 12 }}>
              Quote snapshots · USD
            </span>
          </div>

          {symbols.length === 0 ? (
            <p style={muted}>Your watchlist is empty. Add a ticker above.</p>
          ) : (
            <div style={{ display: "grid", gap: 12 }}>
              {symbols.map((symbol) => {
                const quote = quotes[symbol];
                const age = quote
                  ? quoteAge(quote.quote_timestamp)
                  : null;
                const stale = age !== null && age > STALE_AFTER_MS;
                const positive = (quote?.change ?? 0) >= 0;

                return (
                  <article
                    key={symbol}
                    style={{
                      display: "grid",
                      gridTemplateColumns:
                        "minmax(90px, 1fr) repeat(3, minmax(90px, 1fr)) auto",
                      alignItems: "center",
                      gap: 14,
                      padding: 15,
                      borderRadius: 10,
                      background: "#0b1423",
                      border: "1px solid #26344b",
                    }}
                  >
                    <div>
                      <strong style={{ fontSize: 17 }}>{symbol}</strong>

                      <div
                        style={{
                          ...muted,
                          fontSize: 11,
                          marginTop: 5,
                        }}
                      >
                        {quote ? quoteTime(quote) : "Waiting for quote"}
                      </div>
                    </div>

                    <div>
                      <div style={{ ...muted, fontSize: 11 }}>PRICE</div>

                      <strong style={{ fontSize: 16 }}>
                        {quote ? money(quote.current_price) : "—"}
                      </strong>
                    </div>

                    <div>
                      <div style={{ ...muted, fontSize: 11 }}>CHANGE</div>

                      <strong
                        style={{
                          color: quote
                            ? positive
                              ? "#54d69a"
                              : "#ff8888"
                            : "#9eacc2",
                        }}
                      >
                        {quote
                          ? `${positive ? "+" : ""}${money(quote.change)}`
                          : "—"}
                      </strong>
                    </div>

                    <div>
                      <div style={{ ...muted, fontSize: 11 }}>CHANGE %</div>

                      <strong
                        style={{
                          color: quote
                            ? positive
                              ? "#54d69a"
                              : "#ff8888"
                            : "#9eacc2",
                        }}
                      >
                        {quote &&
                          (positive ? (
                            <ArrowUpRight
                              size={15}
                              style={{ verticalAlign: "middle" }}
                            />
                          ) : (
                            <ArrowDownRight
                              size={15}
                              style={{ verticalAlign: "middle" }}
                            />
                          ))}

                        {quote ? percent(quote.change_percent) : "—"}
                      </strong>
                    </div>

                    <div
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: 10,
                      }}
                    >
                      <span
                        title={
                          !quote
                            ? "No quote received"
                            : stale
                              ? "Quote is older than 15 minutes"
                              : "Quote timestamp is recent"
                        }
                        style={{
                          fontSize: 11,
                          color: !quote
                            ? "#e5ae58"
                            : stale
                              ? "#e5ae58"
                              : "#54d69a",
                        }}
                      >
                        {!quote
                          ? "NO DATA"
                          : stale
                            ? "STALE"
                            : "AVAILABLE"}
                      </span>

                      <button
                        type="button"
                        onClick={() => removeSymbol(symbol)}
                        aria-label={`Remove ${symbol}`}
                        title={`Remove ${symbol}`}
                        style={{
                          background: "transparent",
                          color: "#aab6ca",
                          border: "1px solid #344661",
                          borderRadius: 7,
                          padding: 7,
                          cursor: "pointer",
                        }}
                      >
                        <Trash2 size={15} />
                      </button>
                    </div>
                  </article>
                );
              })}
            </div>
          )}
        </section>

        <section
          style={{
            ...cardStyle,
            marginTop: 22,
            display: "flex",
            gap: 12,
            alignItems: "flex-start",
          }}
        >
          <Activity size={20} color="#83aeea" />

          <div>
            <strong>Data and risk notice</strong>

            <p style={{ ...muted, fontSize: 13, lineHeight: 1.6 }}>
              This panel displays Finnhub quote snapshots. It does not provide
              continuous trade-by-trade streaming. Quotes may be delayed or
              unchanged outside regular market hours. A quote is marked stale
              when its timestamp is more than 15 minutes old. No orders,
              brokerage connections, or trading actions are available here.
            </p>
          </div>
        </section>

        <footer style={{ ...muted, fontSize: 12, marginTop: 24 }}>
          AGENT-0001 · LOCAL-FIRST · FOUNDER CONTROLLED · FINNHUB MARKET DATA
        </footer>
      </div>
    </main>
  );
}
