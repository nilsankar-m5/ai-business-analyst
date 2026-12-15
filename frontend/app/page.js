"use client";

import { useEffect, useState } from "react";

export default function Home() {
  const [health, setHealth] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetch(`${process.env.NEXT_PUBLIC_API_BASE_URL}/health`)
      .then((response) => {
        if (!response.ok) {
          throw new Error("Backend connection failed");
        }

        return response.json();
      })
      .then((result) => setHealth(result.data))
      .catch((error) => setError(error.message));
  }, []);

  return (
    <main className="min-h-screen bg-slate-950 text-white p-10">
      <h1 className="text-3xl font-bold">
        AI Business Analyst
      </h1>

      <p className="mt-2 text-slate-400">
        Application Foundation Test
      </p>

      <div className="mt-8 rounded-xl bg-slate-900 p-6">
        {error ? (
          <p className="text-red-400">{error}</p>
        ) : health ? (
          <div className="space-y-3">
            <p>Application: {health.application}</p>

            <p className="text-green-400">
              Backend: {health.backend}
            </p>

            <p className="text-green-400">
              Database: {health.database}
            </p>
          </div>
        ) : (
          <p>Connecting to backend...</p>
        )}
      </div>
    </main>
  );
}