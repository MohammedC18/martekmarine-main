import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, LockKey, EnvelopeSimple, User as UserIcon } from "@phosphor-icons/react";
import { http } from "@/lib/http";
import { useAuth } from "@/lib/auth";
import { toast } from "sonner";
import { AuthShell } from "@/pages/LoginPage";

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

export default function SignupPage() {
  const { user, loading, refresh } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: "", email: "", password: "" });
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
    const name = form.name.trim();
    if (!email || !form.password) {
      setError("Email and password are required.");
      return;
    }
    if (form.password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    setBusy(true);
    try {
      const res = await http.post("/auth/signup", { email, password: form.password, name });
      await refresh();
      toast.success(`Welcome, ${res.data.user.name || res.data.user.email}`);
      navigate("/my-quotes", { replace: true });
    } catch (err) {
      const msg = formatDetail(err?.response?.data?.detail) || "Signup failed. Please try again.";
      setError(msg);
      toast.error(msg);
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthShell>
      <p className="mk-mono text-[11px] tracking-[0.3em] uppercase text-[#FF4F00] mb-3">
        ◢ Create account
      </p>
      <h1 className="mk-heading text-3xl md:text-4xl font-black uppercase leading-[0.95]">
        Save every
        <br />
        <span className="text-slate-400">quote you send.</span>
      </h1>
      <p className="mt-4 text-slate-600 leading-relaxed text-[15px]">
        Open a Martek Marine account to track quote replies, lead times and
        history in one place.
      </p>

      <form data-testid="signup-form" onSubmit={submit} className="mt-7 space-y-5">
        <div>
          <label className="mk-label" htmlFor="su-name">Full name</label>
          <div className="relative">
            <UserIcon size={16} weight="bold" className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              id="su-name"
              data-testid="signup-name-input"
              className="mk-field pl-11"
              value={form.name}
              onChange={(e) => setField("name", e.target.value)}
              placeholder="Capt. R. Singh"
              autoComplete="name"
            />
          </div>
        </div>
        <div>
          <label className="mk-label" htmlFor="su-email">Email *</label>
          <div className="relative">
            <EnvelopeSimple size={16} weight="bold" className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              id="su-email"
              data-testid="signup-email-input"
              type="email"
              required
              className="mk-field pl-11"
              value={form.email}
              onChange={(e) => setField("email", e.target.value)}
              placeholder="you@fleet.com"
              autoComplete="email"
            />
          </div>
        </div>
        <div>
          <label className="mk-label" htmlFor="su-password">Password * <span className="text-slate-400 normal-case">(min 8 characters)</span></label>
          <div className="relative">
            <LockKey size={16} weight="bold" className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              id="su-password"
              data-testid="signup-password-input"
              type="password"
              required
              className="mk-field pl-11"
              value={form.password}
              onChange={(e) => setField("password", e.target.value)}
              placeholder="••••••••"
              autoComplete="new-password"
            />
          </div>
        </div>

        {error && (
          <div
            data-testid="signup-error"
            className="border border-red-300 bg-red-50 text-red-700 px-4 py-3 mk-mono text-[11px] tracking-[0.1em]"
          >
            {error}
          </div>
        )}

        <button
          type="submit"
          data-testid="signup-submit-button"
          disabled={busy}
          className="group w-full inline-flex items-center justify-center gap-3 bg-[#FF4F00] hover:bg-[#E64600] disabled:opacity-60 text-white px-6 py-4 mk-mono text-[12px] tracking-[0.22em] uppercase transition-colors"
        >
          {busy ? "Creating…" : "Create account"}
          {!busy && <ArrowRight size={16} weight="bold" className="group-hover:translate-x-1 transition-transform" />}
        </button>
      </form>

      <div className="mt-8 pt-6 border-t border-slate-200">
        <p className="text-sm text-slate-600">
          Already have an account?{" "}
          <Link
            data-testid="signup-login-link"
            to="/login"
            className="mk-link text-[#0B111A] font-semibold"
          >
            Sign in
          </Link>
          .
        </p>
      </div>
    </AuthShell>
  );
}
