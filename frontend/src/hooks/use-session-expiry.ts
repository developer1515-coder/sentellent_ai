import { useEffect, useRef } from "react";
import { useAuth, SESSION_EXPIRED_EVENT } from "@/lib/auth";
import { useToast } from "@/hooks/use-toast";

/**
 * Listens for the global `session:expired` event — fired when:
 *   - a background token refresh fails (refresh token expired / revoked), OR
 *   - any API call returns HTTP 401
 *
 * Shows a single toast, then logs the user out. The deduplication ref ensures
 * we only fire once even if multiple 401s arrive at the same time.
 */
export function useSessionExpiry() {
  const { logout, isAuthenticated } = useAuth();
  const { toast } = useToast();
  const firedRef = useRef(false);

  useEffect(() => {
    if (!isAuthenticated) {
      firedRef.current = false; // reset so the message can show again after re-login
      return;
    }

    const handle = () => {
      if (firedRef.current) return; // deduplicate
      firedRef.current = true;

      toast({
        title: "Session expired",
        description:
          "Your session has expired or been revoked. Please sign in again.",
        variant: "destructive",
        duration: 5000,
      });

      // Short delay so the toast renders before the redirect
      setTimeout(() => {
        logout();
      }, 800);
    };

    window.addEventListener(SESSION_EXPIRED_EVENT, handle);
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, handle);
  }, [isAuthenticated, logout, toast]);
}
