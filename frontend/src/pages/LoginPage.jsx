import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Anchor, ArrowLeft, ArrowRight, LockKey, EnvelopeSimple } from "@phosphor-icons/react";
import { http } from "@/lib/http";
import { useAuth } from "@/lib/auth";
import { toast } from "sonner";

function formatDetail(detail) {
  if (detail == null) return "";
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail))
    return detail
      .map((e) => (e && typeof e.msg === "string" ? e.msg : ""))
      .filter(Boolean)
      .join(" · ");
  return "";
}

/**
 * Email + password sign-in page.
 * (Google Sign-In endpoint stays in the backend but is not surfaced in the UI.)
 */
export default function LoginPage() {
  const { user, loading, refresh } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({ email: "", password: "" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!loading && user) navigate("/my-quotes", { replace: true });
  }, [user, loading, navigate]);

  const setField = (k, v) => setForm((s) => ({ ...s, [k]: v }));

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    const email = form.email.trim();
    if (!email || !form.password) {
      setError("Please enter your email and password.");
      return;
    }
    setBusy(true);
    try {
      const res = await http.post("/auth/login", { email, password: form.password });
      await refresh();
      toast.success(`Welcome back, ${res.data.user.name || res.data.user.email}`);
      navigate("/my-quotes", { replace: true });
    } catch (err) {
      const msg = formatDetail(err?.response?.data?.detail) || "Login failed. Please try again.";
      setError(msg);
      toast.error(msg);
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthShell>
      <p className="mk-mono text-[11px] tracking-[0.3em] uppercase text-[#FF4F00] mb-3">
        ◢ Sign in
      </p>
      <h1 className="mk-heading text-3xl md:text-4xl font-black uppercase leading-[0.95]">
        Track your
        <br />
        <span className="text-slate-400">quote requests.</span>
      </h1>
      <p className="mt-4 text-slate-600 leading-relaxed text-[15px]">
        Sign in to review every quote you&apos;ve submitted to Martek Marine,
        check statuses and read our team&apos;s replies.
      </p>

      <form
        data-testid="login-form"
        onSubmit={submit}
        className="mt-7 space-y-5"
      >
        <div>
          <label className="mk-label" htmlFor="lp-email">Email</label>
          <div className="relative">
            <EnvelopeSimple size={16} weight="bold" className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              id="lp-email"
              data-testid="login-email-input"
              className="mk-field pl-11"
              type="email"
              required
              value={form.email}
              onChange={(e) => setField("email", e.target.value)}
              placeholder="you@fleet.com"
              autoComplete="email"
            />
          </div>
        </div>
        <div>
          <div className="flex items-baseline justify-between mb-2">
            <label className="mk-label !mb-0" htmlFor="lp-password">Password</label>
            <Link
              data-testid="login-forgot-password-link"
              to="/forgot-password"
              className="mk-mono text-[10px] tracking-[0.2em] uppercase text-[#FF4F00] hover:underline"
            >
              Forgot?
            </Link>
          </div>
          <div className="relative">
            <LockKey size={16} weight="bold" className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              id="lp-password"
              data-testid="login-password-input"
              className="mk-field pl-11"
              type="password"
              required
              value={form.password}
              onChange={(e) => setField("password", e.target.value)}
              placeholder="••••••••"
              autoComplete="current-password"
            />
          </div>
        </div>

        {error && (
          <div
            data-testid="login-error"
            className="border border-red-300 bg-red-50 text-red-700 px-4 py-3 mk-mono text-[11px] tracking-[0.1em]"
          >
            {error}
          </div>
        )}

        <button
          type="submit"
          data-testid="login-submit-button"
          disabled={busy}
          className="group w-full inline-flex items-center justify-center gap-3 bg-[#0B111A] hover:bg-[#FF4F00] disabled:opacity-60 text-white px-6 py-4 mk-mono text-[12px] tracking-[0.22em] uppercase transition-colors"
        >
          {busy ? "Signing in…" : "Sign in"}
          {!busy && <ArrowRight size={16} weight="bold" className="group-hover:translate-x-1 transition-transform" />}
        </button>
      </form>

      <div className="mt-8 pt-6 border-t border-slate-200">
        <p className="text-sm text-slate-600">
          New to Martek Marine?{" "}
          <Link
            data-testid="login-register-link"
            to="/signup"
            className="mk-link text-[#0B111A] font-semibold"
          >
            Create an account
          </Link>
          .
        </p>
      </div>
    </AuthShell>
  );
}

/** Shared shell for /login /signup /forgot-password /reset-password */
export function AuthShell({ children }) {
  return (
    <div className="min-h-screen bg-[#0B111A] text-white flex flex-col mk-grain relative overflow-hidden">
      <img
        src="https://images.pexels.com/photos/18641968/pexels-photo-18641968.jpeg?auto=compress&cs=tinysrgb&w=2000&q=80"
        alt=""
        className="absolute inset-0 w-full h-full object-cover opacity-30"
      />
      <div className="absolute inset-0 bg-gradient-to-b from-[#0B111A]/60 via-[#0B111A]/85 to-[#0B111A]" />

      <header className="relative z-10 max-w-7xl mx-auto w-full px-6 md:px-10 py-6 flex items-center justify-between">
        <Link
          data-testid="auth-back-home"
          to="/"
          className="inline-flex items-center gap-2 group text-white"
        >
          <span className="inline-flex items-center justify-center w-9 h-9 bg-[#FF4F00]">
            <Anchor size={18} weight="bold" />
          </span>
          <span className="mk-heading font-black text-[15px] tracking-tight">
            MARTEK<span className="text-[#FF4F00]">·</span>MARINE
          </span>
        </Link>
        <Link
          to="/"
          className="mk-mono text-[11px] tracking-[0.2em] uppercase text-white/70 hover:text-white inline-flex items-center gap-2"
        >
          <ArrowLeft size={14} weight="bold" /> Back to site
        </Link>
      </header>

      <main className="relative z-10 flex-1 flex items-center justify-center px-6 py-10">
        <div
          data-testid="auth-panel"
          className="w-full max-w-md bg-white text-[#0B111A] p-8 md:p-10 border border-white/10 shadow-2xl"
        >
          {children}
        </div>
      </main>

      <footer className="relative z-10 py-6 text-center mk-mono text-[10px] tracking-[0.25em] uppercase text-white/40">
        © {new Date().getFullYear()} Martek Marine Services LLP
      </footer>
    </div>
  );
}
