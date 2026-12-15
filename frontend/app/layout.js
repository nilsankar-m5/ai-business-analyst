import "./globals.css";

export const metadata = {
  title: "AI Business Analyst",
  description: "Local application foundation diagnostic",
};

export default function RootLayout({ children }) {
  return (
    <html
      lang="en"
      className="h-full antialiased"
    >
      <body className="min-h-full flex flex-col">{children}</body>
    </html>
  );
}
