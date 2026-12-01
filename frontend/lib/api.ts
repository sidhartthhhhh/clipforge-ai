const base = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
export type Health = { status: "alive" | "ready" | "unavailable" };
export type SystemStatus = {
  dependencies: { database: boolean; redis: boolean };
  workers: string;
  publishing: string;
};
export async function get<T>(path: string): Promise<T> {
  const response = await fetch(`${base}${path}`, {
    signal: AbortSignal.timeout(10000),
    cache: "no-store",
    credentials: "include",
  });
  if (!response.ok)
    throw new Error(
      response.status === 403
        ? "Staff session required for operational details."
        : `Service returned HTTP ${response.status}`,
    );
  return response.json() as Promise<T>;
}
