import { useState, useEffect } from "react";
import { useLocation } from "wouter";
import { useGetGoogleAuthUrl } from "@/lib/api-client";
import { Button } from "@/components/ui/button";
import { SiGoogle } from "react-icons/si";
import { Loader2 } from "lucide-react";

export default function Login() {
  const [, setLocation] = useLocation();
  const [demoLoading, setDemoLoading] = useState(false);

  const searchParams = new URLSearchParams(window.location.search);
  const tokenParam = searchParams.get("token") ?? searchParams.get("access_token");
  const refreshParam = searchParams.get("refresh_token");

  useEffect(() => {
    if (tokenParam) {
      localStorage.setItem("access_token", tokenParam);
      if (refreshParam) localStorage.setItem("refresh_token", refreshParam);
      window.history.replaceState({}, document.title, window.location.pathname);
      setLocation("/dashboard");
    } else if (localStorage.getItem("access_token")) {
      setLocation("/dashboard");
    }
  }, [tokenParam, refreshParam, setLocation]);

  const { data: authData, isLoading } = useGetGoogleAuthUrl();

  // The backend returns { auth_url, state } — not { url }
  const googleAuthUrl = authData?.auth_url ?? null;
  const isGoogleConfigured = (() => {
    if (!googleAuthUrl) return false;
    try {
      return !!new URL(googleAuthUrl).searchParams.get("client_id");
    } catch {
      return false;
    }
  })();

  const handleGoogleLogin = () => {
    if (googleAuthUrl) window.location.href = googleAuthUrl;
  };

  const handleDemoLogin = async () => {
    setDemoLoading(true);
    try {
      const res = await fetch("/api/v1/auth/demo-login", { method: "POST" });
      const body = (await res.json()) as { data?: { access_token: string; refresh_token?: string }; token?: string };
      const access = body.data?.access_token ?? (body as { token?: string }).token;
      const refresh = body.data?.refresh_token;
      if (access) {
        localStorage.setItem("access_token", access);
        if (refresh) localStorage.setItem("refresh_token", refresh);
        setLocation("/dashboard");
      }
    } catch {
      /* ignore */
    } finally {
      setDemoLoading(false);
    }
  };

  return (
    <div className="min-h-screen w-full flex flex-col items-center justify-center bg-background text-foreground">
      <div className="w-full max-w-sm space-y-8 px-6">

        {/* Logo mark */}
        <div className="flex flex-col items-center space-y-3">
          <div className="w-12 h-12 rounded-xl bg-primary/20 border border-primary/30 flex items-center justify-center">
            <span className="text-primary font-bold text-xl">C</span>
          </div>
          <div className="text-center space-y-1">
            <h1 className="text-2xl font-semibold tracking-tight">Chief of Staff AI</h1>
            <p className="text-sm text-muted-foreground">
              Your intelligent command centre
            </p>
          </div>
        </div>

        <div className="space-y-3">
          {/* Google OAuth — only show if configured */}
          {isGoogleConfigured && (
            <Button
              className="w-full h-11 bg-foreground text-background hover:bg-foreground/90 font-medium"
              onClick={handleGoogleLogin}
              disabled={isLoading}
              data-testid="button-google-login"
            >
              {isLoading ? (
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              ) : (
                <SiGoogle className="mr-2 h-4 w-4" />
              )}
              Continue with Google
            </Button>
          )}

        </div>

        {/* Status note */}
        <div className="space-y-2">
          {!isGoogleConfigured && !isLoading && (
            <div className="rounded-lg border border-amber-500/20 bg-amber-500/5 px-4 py-3">
              <p className="text-xs text-amber-400/80 text-center leading-relaxed">
                Google OAuth is not configured yet.{" "}
                <br />
                Set <code className="font-mono text-amber-400">GOOGLE_CLIENT_ID</code> and{" "}
                <code className="font-mono text-amber-400">GOOGLE_CLIENT_SECRET</code> to enable it.
              </p>
            </div>
          )}
        </div>

      </div>
    </div>
  );
}
