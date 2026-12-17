export class ApiError extends Error {
  constructor(message, code, details) {
    super(message);
    this.code = code;
    this.details = details;
  }
}

export async function workspaceRequest(path, { method = "GET", body, signal, file = false } = {}) {
  const base = process.env.NEXT_PUBLIC_API_BASE_URL?.trim()?.replace(/\/+$/, "");
  if (!base) throw new ApiError("Configure the local API address.", "API_UNCONFIGURED");
  const upload = body instanceof FormData;
  const headers = method === "GET" ? {} : { "X-Local-Action": "1" };
  if (body !== undefined && !upload) headers["Content-Type"] = "application/json";
  let response;
  try {
    response = await fetch(base + path, {
      method, headers, signal, cache: "no-store",
      credentials: "omit",
      body: body === undefined || upload ? body : JSON.stringify(body),
    });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new ApiError("The local backend could not be reached.", "API_UNREACHABLE");
  }
  if (file && response.ok) {
    const disposition = response.headers.get("Content-Disposition");
    return { blob: await response.blob(), filename: disposition?.match(/filename="?([\w.-]+)"?$/)?.[1] ?? "executive-report" };
  }
  const payload = await response.json().catch(() => null);
  if (!response.ok || !payload?.success) {
    throw new ApiError(payload?.error?.message ?? "The backend returned an unexpected response.",
      payload?.error?.code, payload?.error?.details);
  }
  return payload.data;
}

export function apiPath(path, params = {}) {
  const query = new URLSearchParams();
  for (const [name, value] of Object.entries(params)) {
    if (value !== undefined && value !== null) query.set(name, value);
  }
  return query.size ? `${path}?${query}` : path;
}
