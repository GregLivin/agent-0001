
import type { Metadata, Viewport } from "next";
import { ServiceWorkerRegister } from "./service-worker-register";
import FounderAuthGate from "./components/FounderAuthGate";
import "./globals.css";

export const metadata: Metadata = {
  title: "Agent-0001 | Independent AI",
  description: "Agent-0001 standalone AI control center and virtual residence",
  applicationName: "Agent-0001",
  manifest: "/manifest.json",
  appleWebApp: {
    capable: true,
    statusBarStyle: "black-translucent",
    title: "Agent-0001",
  },
  icons: {
    icon: "/agent-0001-icon.svg",
    apple: "/agent-0001-icon.svg",
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#080d18",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <ServiceWorkerRegister />
        <FounderAuthGate>{children}</FounderAuthGate>
      </body>
    </html>
  );
}
