import type { Metadata } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import { ReactNode } from "react";
import { Providers } from "@/components/providers";
import Sidebar from "@/components/sidebar/Sidebar";
import ChatContainer from "@/components/chat/ChatContainer";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });
const jetbrains = JetBrains_Mono({ subsets: ["latin"], variable: "--font-mono" });

export const metadata: Metadata = {
  title: "AURA — Agentic User-Reflection Reasoning Assistant",
  description: "Premium AI-powered LinkedIn post generator",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className={`${inter.variable} ${jetbrains.variable} antialiased bg-background text-foreground`}>
        <Providers>
          <main className="w-full min-h-dvh grid" style={{ gridTemplateColumns: "300px 1fr" }}>
            <Sidebar />
            <ChatContainer />
          </main>
        </Providers>
      </body>
    </html>
  );
}
