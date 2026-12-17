import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Clear Air Window | Campus Cricket Smog Planner",
  description:
    "Confidence-weighted winter AQI ground comparison and Strands Agents practice planner",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full flex flex-col font-sans">{children}</body>
    </html>
  );
}
