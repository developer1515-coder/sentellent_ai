import { useEffect, useState } from "react";
import { useLocation } from "wouter";
import { Loader2 } from "lucide-react";

export default function AuthCallback() {
  const [, setLocation] = useLocation();
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);

    const err = params.get("error");
    if (err) {
      setError("Google sign-in was cancelled or failed. Please try again.");
      setTimeout(() => setLocation("/login"), 3000);
      return;
    }

    // Backend may send `access_token` (new) or `token` (legacy) 
    const accessToken = params.get("access_token") ?? params.get("token");
    const refreshToken = params.get("refresh_token");

    if (!accessToken) {
      setError("No token received. Redirecting to login…");
      setTimeout(() => setLocation("/login"), 2000);
      return;
    }

    localStorage.setItem("access_token", accessToken);
    if (refreshToken) {
      localStorage.setItem("refresh_token", refreshToken);
    }

    // Clean sensitive tokens from the URL bar immediately
    window.history.replaceState({}, document.title, window.location.pathname);

    setLocation("/dashboard");
  }, [setLocation]);

  return (
    <div className="min-h-screen w-full flex flex-col items-center justify-center bg-background text-foreground">
      <div className="flex flex-col items-center space-y-4">
        {error ? (
          <>
            <div className="rounded-lg border border-destructive/30 bg-destructive/10 px-6 py-4 text-center max-w-sm">
              <p className="text-sm text-destructive">{error}</p>
            </div>
            <p className="text-xs text-muted-foreground">Redirecting to login…</p>
          </>
        ) : (
          <>
            <Loader2 className="h-8 w-8 animate-spin text-primary" />
            <p className="text-sm text-muted-foreground">Signing you in…</p>
          </>
        )}
      </div>
    </div>
  );
}
