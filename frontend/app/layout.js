import ApplicationShell from "@/components/application-shell";
import "./globals.css";

export const metadata = {
  title: "AI Business Analyst",
  description: "Local-first business analytics and decision support from Nilsankar's Lab.",
  applicationName: "AI Business Analyst",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en" className="antialiased">
      <body>
        <ApplicationShell>{children}</ApplicationShell>
      </body>
    </html>
  );
}
