"use client";

import dynamic from "next/dynamic";
import Link from "next/link";

const ResidenceScene = dynamic(
  () => import("../components/residence/ResidenceScene"),
  { ssr: false }
);

export default function ResidencePage() {
  return (
    <main style={{
      minHeight: "100vh",
      padding: "22px",
      color: "#f3eee5",
      background: "linear-gradient(145deg, #101a27, #172333)"
    }}>
      <header style={{
        display: "flex", justifyContent: "space-between",
        alignItems: "center", gap: 16, flexWrap: "wrap",
        marginBottom: 18
      }}>
        <div>
          <p style={{ color: "#c6a77e", fontSize: 11, letterSpacing: 3 }}>
            PRIVATE DIGITAL RESIDENCE
          </p>
          <h1 style={{ fontSize: 30, margin: "5px 0" }}>
            Agent-0001 | Beachfront Penthouse
          </h1>
          <p style={{ color: "#aab7c5", fontSize: 13 }}>
            Two floors · Ocean terrace · Private luxury garage
          </p>
        </div>
        <Link href="/" style={{
          color: "#e6d1b2", border: "1px solid #657789",
          borderRadius: 9, padding: "10px 14px", textDecoration: "none",
          fontSize: 13
        }}>
          Return to Dashboard
        </Link>
      </header>

      <section style={{
        overflow: "hidden", borderRadius: 16,
        border: "1px solid #566779",
        boxShadow: "0 20px 55px #0008"
      }}>
        <ResidenceScene />
      </section>

      <section style={{
        display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(190px,1fr))",
        gap: 10, marginTop: 16
      }}>
        {[
          ["GROUND FLOOR", "Entrance, living, kitchen, dining, office, conference room and terrace"],
          ["UPPER FLOOR", "Master suite, lounge, fitness room, library, balcony and storage"],
          ["PRIVATE GARAGE", "Three placeholder luxury vehicles and attached garage"],
          ["CURRENT MILESTONE", "Walkable architecture and basic character physics"]
        ].map(([heading, description]) => (
          <article key={heading} style={{
            padding: 14, border: "1px solid #35485b",
            borderRadius: 12, background: "#101a2acc"
          }}>
            <strong style={{ color: "#d9bd96", fontSize: 11 }}>{heading}</strong>
            <p style={{ color: "#b4c0cc", fontSize: 12, lineHeight: 1.6, marginBottom: 0 }}>
              {description}
            </p>
          </article>
        ))}
      </section>
      <p style={{ color: "#8191a2", fontSize: 11, marginTop: 14 }}>
        Development build: room interactions, autonomous routines, saved position,
        and live Agent-0001 integration are not connected yet.
      </p>
    </main>
  );
}