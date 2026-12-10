export async function api<T>(
  path: string,
  body?: unknown,
  method?: string,
): Promise<T> {
  const res = await fetch(path, {
    credentials: "same-origin",
    method: method ?? (body ? "POST" : "GET"),
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok)
    throw new Error(
      res.status === 401
        ? "Sign in to continue."
        : res.status === 403
          ? "This account or request is not permitted."
          : "Request failed or expired. Please try again.",
    );
  return res.json() as Promise<T>;
}
