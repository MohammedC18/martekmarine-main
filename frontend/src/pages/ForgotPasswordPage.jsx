import React, { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, EnvelopeSimple, CheckCircle } from "@phosphor-icons/react";
import { http } from "@/lib/http";
import { toast } from "sonner";
import { AuthShell } from "@/pages/LoginPage";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    if (!email.trim()) return;
    setBusy(true);
    try {
      await http.post("/auth/forgot-password", { email: email.trim() });
      setDone(true);
      toast.success("If an account exists for that email, we've issued a reset link.");
    } catch {
      // Server always returns 200; fall through — but keep UX consistent.
      setDone(true);
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthShell>
      <p className="mk-mono text-[11px] tracking-[0.3em] uppercase text-[#FF4F00] mb-3">
        ◢ Password reset
      </p>
      <h1 className="mk-heading text-3xl md:text-4xl font-black uppercase leading-[0.95]">
        Forgot your
        <br />
        <span className="text-slate-400">password?</span>
      </h1>

      {done ? (
        <div
          data-testid="forgot-success"
          className="mt-7 border border-emerald-300 bg-emerald-50 text-emerald-800 p-5"
        >
          <CheckCircle size={20} weight="fill" className="text-emerald-600 mb-2" />
          <p className="text-[15px] leading-relaxed">
            If an account exists for <span className="font-semibold break-all">{email}</span>,
            we&apos;ve sent a password reset link. It expires in 30 minutes.
          </p>
          <p className="mt-3 mk-mono text-[10px] tracking-[0.2em] uppercase text-emerald-700">
            Check your inbox — including the spam folder.
          </p>
        </div>
      ) : (
        <>
          <p className="mt-4 text-slate-600 leading-relaxed text-[15px]">
            Enter the email you used to sign up and we&apos;ll issue a reset link.
          </p>
          <form data-testid="forgot-form" onSubmit={submit} className="mt-7 space-y-5">
            <div>
              <label className="mk-label" htmlFor="fp-email">Email</label>
              <div className="relative">
                <EnvelopeSimple size={16} weight="bold" className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400" />
                <input
                  id="fp-email"
                  data-testid="forgot-email-input"
                  type="email"
                  required
                  className="mk-field pl-11"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@fleet.com"
                  autoComplete="email"
                />
              </div>
            </div>
            <button
              type="submit"
              data-testid="forgot-submit-button"
              disabled={busy}
              className="group w-full inline-flex items-center justify-center gap-3 bg-[#0B111A] hover:bg-[#FF4F00] disabled:opacity-60 text-white px-6 py-4 mk-mono text-[12px] tracking-[0.22em] uppercase transition-colors"
            >
              {busy ? "Sending…" : "Send reset link"}
              {!busy && <ArrowRight size={16} weight="bold" className="group-hover:translate-x-1 transition-transform" />}
            </button>
          </form>
        </>
      )}

      <div className="mt-8 pt-6 border-t border-slate-200">
        <p className="text-sm text-slate-600">
          Remember your password?{" "}
          <Link to="/login" className="mk-link text-[#0B111A] font-semibold">
            Sign in
          </Link>
          .
        </p>
      </div>
    </AuthShell>
  );
}
