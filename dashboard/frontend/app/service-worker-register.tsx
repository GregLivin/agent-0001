"use client";

import { useEffect } from "react";

export function ServiceWorkerRegister() {
  useEffect(() => {
    if ("serviceWorker" in navigator && window.location.protocol === "https:") {
      void navigator.serviceWorker.register("/sw.js").catch((error) => {
        console.error("Agent-0001 service worker registration failed:", error);
      });
    }
  }, []);

  return null;
}
