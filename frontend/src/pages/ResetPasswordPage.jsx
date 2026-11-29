import React, { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { ArrowRight, LockKey, CheckCircle } from "@phosphor-icons/react";
import { http } from "@/lib/http";
import { useAuth } from "@/lib/auth";
import { toast } from "sonner";
import { AuthShell } from "@/pages/LoginPage";

function formatDetail(detail) {
  if (detail == null) return "";
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail))
    return detail.map((e) => (e && typeof e.msg === "string" ? e.msg : "")).filter(Boolean).join(" · ");
  return "";
}

export default function ResetPasswordPage() {
  const [params] = useSearchParams();
  const [token, setToken] = useState(params.get("token") || "");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const { refresh } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    const t = params.get("token");
    if (t) setToken(t);
  }, [params]);

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    if (!token) {
      setError("Missing reset token. Please use the link from your reset email.");
      return;
    }
    if (password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    if (password !== confirm) {
      setError("Passwords do not match.");
      return;
    }
    setBusy(true);
    try {
      await http.post("/auth/reset-password", { token, password });
      await refresh();
      toast.success("Password updated. You're signed in.");
      navigate("/my-quotes", { replace: true });
    } catch (err) {
      const msg = formatDetail(err?.response?.data?.detail) || "Could not reset password.";
      setError(msg);
      toast.error(msg);
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthShell>
      <p className="mk-mono text-[11px] tracking-[0.3em] uppercase text-[#FF4F00] mb-3">
        ◢ New password
      </p>
      <h1 className="mk-heading text-3xl md:text-4xl font-black uppercase leading-[0.95]">
        Set a new
        <br />
        <span className="text-slate-400">password.</span>
      </h1>
      <p className="mt-4 text-slate-600 leading-relaxed text-[15px]">
        Enter your new password below. This link is valid for 30 minutes and
        can only be used once.
      </p>

      <form data-testid="reset-form" onSubmit={submit} className="mt-7 space-y-5">
        {!params.get("token") && (
          <div>
            <label className="mk-label" htmlFor="rp-token">Reset token</label>
            <input
              id="rp-token"
              data-testid="reset-token-input"
              className="mk-field mk-mono text-[13px]"
              value={token}
              onChange={(e) => setToken(e.target.value)}
              placeholder="Paste the token from your reset link"
              required
            />
          </div>
        )}
        <div>
          <label className="mk-label" htmlFor="rp-password">New password</label>
          <div className="relative">
            <LockKey size={16} weight="bold" className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              id="rp-password"
              data-testid="reset-password-input"
              type="password"
              required
              className="mk-field pl-11"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="At least 8 characters"
              autoComplete="new-password"
            />
          </div>
        </div>
        <div>
          <label className="mk-label" htmlFor="rp-confirm">Confirm password</label>
          <div className="relative">
            <CheckCircle size={16} weight="bold" className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              id="rp-confirm"
              data-testid="reset-confirm-input"
              type="password"
              required
              className="mk-field pl-11"
              value={confirm}
              onChange={(e) => setConfirm(e.target.value)}
              placeholder="Repeat the new password"
              autoComplete="new-password"
            />
          </div>
        </div>

        {error && (
          <div
            data-testid="reset-error"
            className="border border-red-300 bg-red-50 text-red-700 px-4 py-3 mk-mono text-[11px] tracking-[0.1em]"
          >
            {error}
          </div>
        )}

        <button
          type="submit"
          data-testid="reset-submit-button"
          disabled={busy}
          className="group w-full inline-flex items-center justify-center gap-3 bg-[#FF4F00] hover:bg-[#E64600] disabled:opacity-60 text-white px-6 py-4 mk-mono text-[12px] tracking-[0.22em] uppercase transition-colors"
        >
          {busy ? "Updating…" : "Update password"}
          {!busy && <ArrowRight size={16} weight="bold" className="group-hover:translate-x-1 transition-transform" />}
        </button>
      </form>

      <div className="mt-8 pt-6 border-t border-slate-200">
        <p className="text-sm text-slate-600">
          Need a fresh link?{" "}
          <Link to="/forgot-password" className="mk-link text-[#0B111A] font-semibold">
            Request another
          </Link>
          .
        </p>
      </div>
    </AuthShell>
  );
}
