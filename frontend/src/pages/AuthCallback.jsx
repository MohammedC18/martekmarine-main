import { useEffect, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { http } from "@/lib/http";
import { useAuth } from "@/lib/auth";
import { toast } from "sonner";

/**
 * Handles the return URL fragment: #session_id=...
 * Sends session_id to backend, backend sets httpOnly cookie, we then redirect.
 * REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
 */
export default function AuthCallback() {
  const navigate = useNavigate();
  const { refresh } = useAuth();
  const processed = useRef(false);

  useEffect(() => {
    if (processed.current) return;
    processed.current = true;

    const hash = window.location.hash || "";
    const match = hash.match(/session_id=([^&]+)/);
    const sessionId = match ? decodeURIComponent(match[1]) : null;

    (async () => {
      if (!sessionId) {
        navigate("/login", { replace: true });
        return;
      }
      try {
        const res = await http.post("/auth/session", { session_id: sessionId });
        // Clear the hash so the token never lingers in the URL
        window.history.replaceState(
          null,
          "",
          window.location.pathname + window.location.search
        );
        await refresh();
        toast.success(`Signed in as ${res.data.user.name}`);
        navigate("/my-quotes", { replace: true, state: { user: res.data.user } });
      } catch (e) {
        console.error(e);
        toast.error("Sign-in failed. Please try again.");
        navigate("/login", { replace: true });
      }
    })();
  }, [navigate, refresh]);

  return (
    <div className="min-h-screen bg-[#0B111A] text-white flex items-center justify-center">
      <div className="text-center">
        <div className="mk-mono text-[11px] tracking-[0.3em] uppercase text-[#FF4F00] mb-3">
          ◢ Verifying session
        </div>
        <div className="mk-heading text-2xl font-bold">Signing you in…</div>
      </div>
    </div>
  );
}
