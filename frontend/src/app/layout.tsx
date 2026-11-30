import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "UNEM — Intelligent Meal Planning Platform",
  description: "Personalized meal plans and recipes from available products, diet, and budget in KZT",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ru">
      <body>{children}</body>
    </html>
  );
}
