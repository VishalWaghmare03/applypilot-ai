import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "P_App",
  description: "AI-powered job application automation"
};

export default function RootLayout({
  children
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
