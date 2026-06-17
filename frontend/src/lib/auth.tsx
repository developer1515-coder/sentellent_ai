import { useState, useEffect, useRef, ReactNode } from "react";
import { useLocation } from "wouter";

/** Name of the custom DOM event fired when the session is lost. */
export const SESSION_EXPIRED_EVENT = "session:expired";

/** Decode a JWT payload without verifying the signature (client-side only). */
function decodeJwtPayload(token: string): { exp?: number } | null {
  try {
    const base64 = token.split(".")[1];
    if (!base64) return null;
    const json = atob(base64.replace(/-/g, "+").replace(/_/g, "/"));
    return JSON.parse(json) as { exp?: number };
  } catch {
    return null;
  }
}

/** Returns milliseconds until the token expires, or 0 if already expired / unparseable. */
function msUntilExpiry(token: string): number {
  const payload = decodeJwtPayload(token);
  if (!payload?.exp) return 0;
  return payload.exp * 1000 - Date.now();
}

/** Dispatch the session-expired event so any listener can react (show toast, log out, etc.) */
function dispatchSessionExpired() {
  window.dispatchEvent(new CustomEvent(SESSION_EXPIRED_EVENT));
}

/** Call the backend refresh endpoint. Returns the new tokens, or null on failure. */
async function refreshAccessToken(): Promise<{
  access_token: string;
  refresh_token: string;
} | null> {
  const refreshToken = localStorage.getItem("refresh_token");
  if (!refreshToken) return null;

  try {
    const res = await fetch("/api/v1/auth/refresh", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
    if (!res.ok) return null;
    const body = (await res.json()) as { data: { access_token: string; refresh_token: string } };
    return body.data ?? null;
  } catch {
    return null;
  }
}

export function useAuth() {
  const [token, setToken] = useState<string | null>(
    () => localStorage.getItem("access_token")
  );
  const [, setLocation] = useLocation();
  const refreshTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  /** Schedule a silent token refresh 60 s before expiry. */
  const scheduleRefresh = (accessToken: string) => {
    if (refreshTimerRef.current) clearTimeout(refreshTimerRef.current);

    const ms = msUntilExpiry(accessToken) - 60_000; // 60 s buffer
    if (ms <= 0) {
      void doRefresh();
      return;
    }

    refreshTimerRef.current = setTimeout(() => {
      void doRefresh();
    }, ms);
  };

  const doRefresh = async () => {
    const result = await refreshAccessToken();
    if (result) {
      localStorage.setItem("access_token", result.access_token);
      localStorage.setItem("refresh_token", result.refresh_token);
      setToken(result.access_token);
      scheduleRefresh(result.access_token);
    } else {
      // Refresh failed — fire the global event so the UI can show a message
      dispatchSessionExpired();
    }
  };

  // On mount: start refresh timer for any existing token
  useEffect(() => {
    const current = localStorage.getItem("access_token");
    if (current) scheduleRefresh(current);
    return () => {
      if (refreshTimerRef.current) clearTimeout(refreshTimerRef.current);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Mirror changes from other tabs
  useEffect(() => {
    const onStorage = (e: StorageEvent) => {
      if (e.key === "access_token") {
        const newToken = e.newValue;
        setToken(newToken);
        if (newToken) scheduleRefresh(newToken);
      }
    };
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const login = (accessToken: string, refreshToken?: string) => {
    localStorage.setItem("access_token", accessToken);
    if (refreshToken) localStorage.setItem("refresh_token", refreshToken);
    setToken(accessToken);
    scheduleRefresh(accessToken);
    setLocation("/dashboard");
  };

  const logout = () => {
    if (refreshTimerRef.current) clearTimeout(refreshTimerRef.current);
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    setToken(null);
    setLocation("/login");
  };

  return { token, login, logout, isAuthenticated: !!token };
}

export function ProtectedRoute({ children }: { children: ReactNode }) {
  const { isAuthenticated } = useAuth();
  const [, setLocation] = useLocation();

  useEffect(() => {
    if (!isAuthenticated) {
      setLocation("/login");
    }
  }, [isAuthenticated, setLocation]);

  if (!isAuthenticated) return null;
  return <>{children}</>;
}
