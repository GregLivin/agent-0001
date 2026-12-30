"use client";

import dynamic from "next/dynamic";

const OfficeScene = dynamic(
  () => import("../components/office/OfficeScene"),
  { ssr: false }
);

export default function OfficePage() {
  return (
    <main style={{
      minHeight: "100vh",
      background: "#101722",
      color: "#f4f1e9",
      padding: "24px"
    }}>
      <header style={{ marginBottom: "20px" }}>
        <h1 style={{ fontSize: "30px", fontWeight: 700 }}>
          Agent-0001 | Executive Office
        </h1>
        <p style={{ color: "#aab5c4", marginTop: "6px" }}>
          Private workspace · Interactive 3D environment
        </p>
      </header>

      <section style={{
        overflow: "hidden",
        border: "1px solid #455366",
        borderRadius: "18px",
        background: "#182330",
        boxShadow: "0 20px 60px rgba(0,0,0,0.35)"
      }}>
        <OfficeScene />
      </section>

      <p style={{ color: "#aab5c4", marginTop: "14px", fontSize: "13px" }}>
        Mouse: rotate camera · Scroll: zoom
      </p>
    </main>
  );
}
