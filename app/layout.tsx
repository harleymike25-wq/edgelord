import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "EDGELORD | rebis",
  description: "NFL picks, tracked and graded",
};

export const viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#141211",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="shell">{children}</div>
      </body>
    </html>
  );
}
