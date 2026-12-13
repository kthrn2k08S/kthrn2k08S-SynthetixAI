import type { Metadata } from "next";
import { IBM_Plex_Mono, IBM_Plex_Sans } from "next/font/google";
import type { ReactNode } from "react";
import { MotionProvider } from "@/components/ui/MotionProvider";
import "./globals.css";

const ibmPlexSans = IBM_Plex_Sans({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-sans",
  display: "swap",
});

const ibmPlexMono = IBM_Plex_Mono({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: "SynthetixAI: Multi-Agent Problem & Idea Validator",
  description:
    "Parallel 5-agent prior-art retrieval swarm and multi-round courtroom debate engine for validating technical and hackathon ideas.",
  keywords: [
    "idea validator",
    "prior art search",
    "multi-agent debate",
    "hackathon validation",
    "SynthetixAI",
  ],
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html
      lang="en"
      data-theme="light"
      suppressHydrationWarning
      className={`${ibmPlexSans.variable} ${ibmPlexMono.variable}`}
    >
      <body className="min-h-svh bg-[var(--bg-canvas)] text-[var(--text-primary)]">
        <MotionProvider>{children}</MotionProvider>
      </body>
    </html>
  );
}
