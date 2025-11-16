import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import Link from "next/link";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "NBA AI Tutor - Learn Basketball Through Analysis",
  description: "AI-powered NBA analytics platform that teaches basketball",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <nav className="border-b border-white/10 bg-black/20 backdrop-blur-sm sticky top-0 z-50">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex items-center justify-between h-16">
              <Link href="/" className="flex items-center gap-2">
                <span className="text-2xl">🏀</span>
                <span className="text-xl font-bold text-white">NBA AI Tutor</span>
              </Link>
              <div className="flex items-center gap-6">
                <Link
                  href="/projections"
                  className="text-white/70 hover:text-white transition-colors"
                >
                  Projections
                </Link>
                <Link
                  href="/recap"
                  className="text-white/70 hover:text-white transition-colors"
                >
                  Game Recap
                </Link>
                <Link
                  href="/learn"
                  className="text-white/70 hover:text-white transition-colors"
                >
                  Learn
                </Link>
                <Link
                  href="/"
                  className="text-white/70 hover:text-white transition-colors"
                >
                  Home
                </Link>
              </div>
            </div>
          </div>
        </nav>
        {children}
      </body>
    </html>
  );
}
