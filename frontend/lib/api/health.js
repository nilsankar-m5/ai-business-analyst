export async function fetchHealth(signal) {
  const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();

  if (!baseUrl) {
    return { state: "unknown", message: "Configure the frontend API URL to check local services." };
  }

  try {
    const response = await fetch(`${baseUrl.replace(/\/+$/, "")}/health`, {
      cache: "no-store",
      signal: AbortSignal.any([signal, AbortSignal.timeout(5000)]),
    });
    const result = await response.json().catch(() => null);

    if (response.ok && result?.success === true &&
        result.data?.backend === "online" && result.data?.database === "connected") {
      return { state: "ready" };
    }

    if (response.status === 503 && result?.success === false &&
        result.error?.code === "DATABASE_UNAVAILABLE") {
      return { state: "database-error", message: "The backend responded, but the database connection failed." };
    }

    return { state: "unknown", message: "The backend returned an unexpected health response." };
  } catch (error) {
    if (signal.aborted) throw error;
    return { state: "unreachable", message: "The local backend could not be reached." };
  }
}
