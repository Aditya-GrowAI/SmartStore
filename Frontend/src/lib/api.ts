const TOKEN_KEY = "smartstore_access_token";

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
  overrideToken?: string
): Promise<T> {
  const token = overrideToken ?? getStoredToken();
  const headers = new Headers(options.headers || {});
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const resp = await fetch(path, {
    ...options,
    headers,
  });

  if (!resp.ok) {
    let message = `Request failed (${resp.status})`;
    try {
      const err = await resp.json();
      message = err.detail || err.message || message;
    } catch {
      // ignore json parse error
    }
    throw new Error(message);
  }

  if (resp.status === 204) {
    return undefined as T;
  }
  return resp.json() as Promise<T>;
}
