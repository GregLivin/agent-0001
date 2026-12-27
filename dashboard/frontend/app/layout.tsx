import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Agent-0001 | MY CREW",
  description: "Agent-0001 control room and CREW WORLD simulation",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
