import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Anchor,
  ArrowLeft,
  SignOut,
  Package,
  Clock,
  ChatCircleText,
  CheckCircle,
} from "@phosphor-icons/react";
import { http } from "@/lib/http";
import { useAuth } from "@/lib/auth";
import { toast } from "sonner";

const STATUS_META = {
  new: { label: "New", tone: "bg-slate-100 text-slate-700 border-slate-300" },
  in_review: {
    label: "In review",
    tone: "bg-amber-50 text-amber-800 border-amber-300",
  },
  quoted: {
    label: "Quoted",
    tone: "bg-blue-50 text-blue-800 border-blue-300",
  },
  closed: {
    label: "Closed",
    tone: "bg-emerald-50 text-emerald-800 border-emerald-300",
  },
};

function StatusChip({ value }) {
  const meta = STATUS_META[value] || STATUS_META.new;
  return (
    <span
      data-testid={`quote-status-${value || "new"}`}
      className={`mk-mono text-[10px] tracking-[0.18em] uppercase border px-2.5 py-1 ${meta.tone}`}
    >
      {meta.label}
    </span>
  );
}

export default function MyQuotesPage() {
  const { user, loading, logout } = useAuth();
  const navigate = useNavigate();
  const [quotes, setQuotes] = useState([]);
  const [fetching, setFetching] = useState(true);

  useEffect(() => {
    if (!loading && !user) {
      navigate("/login", { replace: true });
    }
  }, [user, loading, navigate]);

  useEffect(() => {
    let ignore = false;
    (async () => {
      if (!user) return;
      setFetching(true);
      try {
        const res = await http.get("/quotes/me");
        if (!ignore) setQuotes(res.data);
      } catch (e) {
        if (!ignore) {
          console.error(e);
          toast.error("Could not load your quote history.");
        }
      } finally {
        if (!ignore) setFetching(false);
      }
    })();
    return () => {
      ignore = true;
    };
  }, [user]);

  const doLogout = async () => {
    await logout();
    toast.success("Signed out.");
    navigate("/login", { replace: true });
  };

  if (loading || !user) {
    return (
      <div className="min-h-screen bg-white flex items-center justify-center">
        <div className="mk-mono text-[11px] tracking-[0.3em] uppercase text-slate-500">
          Loading…
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-white text-[#0B111A]">
      {/* Top bar */}
      <header className="border-b border-slate-200 sticky top-0 bg-white/85 backdrop-blur-xl z-30">
        <div className="max-w-7xl mx-auto px-6 md:px-10 py-4 flex items-center justify-between gap-4">
          <Link to="/" className="flex items-center gap-2.5">
            <span className="inline-flex items-center justify-center w-9 h-9 bg-[#0B111A] text-white">
              <Anchor size={18} weight="bold" />
            </span>
            <span className="mk-heading font-black text-[15px] tracking-tight text-[#0B111A]">
              MARTEK<span className="text-[#FF4F00]">·</span>MARINE
            </span>
          </Link>
          <div className="flex items-center gap-3 md:gap-5">
            <Link
              to="/"
              className="hidden sm:inline-flex items-center gap-2 mk-mono text-[11px] tracking-[0.2em] uppercase text-slate-600 hover:text-[#0B111A]"
            >
              <ArrowLeft size={14} weight="bold" /> Back to site
            </Link>
            <div
              data-testid="myquotes-user-badge"
              className="hidden sm:flex items-center gap-2.5 pl-4 border-l border-slate-200"
            >
              {user.picture ? (
                <img
                  src={user.picture}
                  alt=""
                  className="w-8 h-8 rounded-full border border-slate-200"
                />
              ) : (
                <span className="w-8 h-8 bg-[#0B111A] text-white flex items-center justify-center mk-heading font-bold">
                  {(user.name || user.email || "?")[0].toUpperCase()}
                </span>
              )}
              <div className="hidden md:flex flex-col">
                <span className="mk-heading font-bold text-sm leading-none">
                  {user.name}
                </span>
                <span className="mk-mono text-[10px] text-slate-500 mt-1">
                  {user.email}
                </span>
              </div>
            </div>
            <button
              data-testid="myquotes-logout"
              onClick={doLogout}
              className="inline-flex items-center gap-2 border border-slate-300 hover:border-[#0B111A] px-3 py-2 mk-mono text-[10px] tracking-[0.2em] uppercase transition-colors"
            >
              <SignOut size={14} weight="bold" /> Sign out
            </button>
          </div>
        </div>
      </header>

      {/* Header */}
      <section className="max-w-7xl mx-auto px-6 md:px-10 pt-12 md:pt-16 pb-6">
        <p className="mk-mono text-[11px] tracking-[0.3em] uppercase text-[#FF4F00] mb-3">
          ◢ Your record
        </p>
        <h1
          data-testid="myquotes-heading"
          className="mk-heading text-4xl md:text-5xl lg:text-6xl font-black uppercase leading-[0.95]"
        >
          My Quote Requests
        </h1>
        <p className="mt-5 max-w-2xl text-slate-600 leading-relaxed">
          Every quote you&apos;ve submitted to Martek Marine, in one place.
          Statuses update as our team responds.
        </p>
      </section>

      {/* Stat strip */}
      <section className="max-w-7xl mx-auto px-6 md:px-10 pt-4">
        <div className="grid grid-cols-2 md:grid-cols-4 border-t border-b border-slate-200 divide-x divide-slate-200">
          {[
            { icon: Package, k: "Total submitted", v: quotes.length },
            {
              icon: Clock,
              k: "In progress",
              v: quotes.filter((q) => ["new", "in_review"].includes(q.status || "new")).length,
            },
            {
              icon: ChatCircleText,
              k: "Quoted",
              v: quotes.filter((q) => q.status === "quoted").length,
            },
            {
              icon: CheckCircle,
              k: "Closed",
              v: quotes.filter((q) => q.status === "closed").length,
            },
          ].map((s) => (
            <div key={s.k} className="py-5 md:py-6 px-4 md:px-6">
              <s.icon size={20} weight="bold" className="text-[#FF4F00]" />
              <div className="mk-heading text-2xl md:text-3xl font-black mt-2">
                {s.v}
              </div>
              <div className="mk-mono text-[10px] tracking-[0.2em] uppercase text-slate-500 mt-1">
                {s.k}
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Quote list */}
      <section className="max-w-7xl mx-auto px-6 md:px-10 py-10 md:py-14">
        {fetching ? (
          <div
            data-testid="myquotes-loading"
            className="border border-slate-200 p-10 mk-mono text-[11px] tracking-[0.2em] uppercase text-slate-500"
          >
            Loading your quotes…
          </div>
        ) : quotes.length === 0 ? (
          <div
            data-testid="myquotes-empty"
            className="border border-slate-200 p-10 md:p-14 text-center bg-slate-50"
          >
            <Package size={28} weight="bold" className="mx-auto text-[#FF4F00]" />
            <h2 className="mk-heading text-2xl md:text-3xl font-bold mt-4">
              No quotes yet
            </h2>
            <p className="mt-3 text-slate-600 max-w-md mx-auto">
              Submit your first spare-part or service request and we&apos;ll
              track it right here.
            </p>
            <Link
              to="/#quote"
              className="mt-6 inline-flex items-center gap-2 bg-[#FF4F00] hover:bg-[#E64600] text-white px-6 py-3 mk-mono text-[11px] tracking-[0.22em] uppercase transition-colors"
            >
              Request a quote
            </Link>
          </div>
        ) : (
          <ul className="space-y-4" data-testid="myquotes-list">
            {quotes.map((q, idx) => {
              const dt =
                typeof q.created_at === "string"
                  ? new Date(q.created_at)
                  : new Date(q.created_at || Date.now());
              const dateStr = dt.toLocaleString(undefined, {
                year: "numeric",
                month: "short",
                day: "2-digit",
                hour: "2-digit",
                minute: "2-digit",
              });
              return (
                <li
                  key={q.id}
                  data-testid={`myquote-item-${idx}`}
                  className="border border-slate-200 hover:border-[#0B111A] p-6 md:p-8 transition-colors group"
                >
                  <div className="flex flex-wrap items-start justify-between gap-3 mb-4">
                    <div className="flex items-center gap-3 flex-wrap">
                      <span className="mk-mono text-[10px] tracking-[0.2em] uppercase text-slate-500">
                        #{q.id.slice(0, 8)}
                      </span>
                      <StatusChip value={q.status || "new"} />
                    </div>
                    <span className="mk-mono text-[10px] tracking-[0.2em] uppercase text-slate-500">
                      {dateStr}
                    </span>
                  </div>
                  <h3 className="mk-heading text-xl md:text-2xl font-bold leading-tight group-hover:text-[#FF4F00] transition-colors">
                    {q.service}
                  </h3>
                  <p className="mt-3 text-slate-700 leading-relaxed whitespace-pre-line">
                    {q.message}
                  </p>
                  <div className="mt-5 grid grid-cols-2 md:grid-cols-4 gap-4 pt-5 border-t border-slate-200">
                    <div>
                      <div className="mk-mono text-[10px] tracking-[0.2em] uppercase text-slate-500">
                        Vessel / IMO
                      </div>
                      <div className="mk-heading font-bold mt-1">{q.vessel || "—"}</div>
                    </div>
                    <div>
                      <div className="mk-mono text-[10px] tracking-[0.2em] uppercase text-slate-500">
                        Company
                      </div>
                      <div className="mk-heading font-bold mt-1">{q.company || "—"}</div>
                    </div>
                    <div>
                      <div className="mk-mono text-[10px] tracking-[0.2em] uppercase text-slate-500">
                        Contact email
                      </div>
                      <div className="mk-heading font-bold mt-1 break-all">
                        {q.email}
                      </div>
                    </div>
                    <div>
                      <div className="mk-mono text-[10px] tracking-[0.2em] uppercase text-slate-500">
                        Phone
                      </div>
                      <div className="mk-heading font-bold mt-1">{q.phone || "—"}</div>
                    </div>
                  </div>
                  {q.reply && (
                    <div
                      data-testid={`myquote-reply-${idx}`}
                      className="mt-5 border-l-2 border-[#FF4F00] bg-slate-50 p-4 md:p-5"
                    >
                      <div className="mk-mono text-[10px] tracking-[0.2em] uppercase text-[#FF4F00] mb-2">
                        ◢ Martek Marine · Reply
                      </div>
                      <p className="text-slate-800 leading-relaxed whitespace-pre-line">
                        {q.reply}
                      </p>
                    </div>
                  )}
                </li>
              );
            })}
          </ul>
        )}
      </section>
    </div>
  );
}
