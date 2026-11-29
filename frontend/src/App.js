import React, { useEffect, useState } from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route, useLocation } from "react-router-dom";
import { Toaster, toast } from "sonner";
import {
  List,
  X,
  ArrowRight,
  ArrowUpRight,
  Phone,
  EnvelopeSimple,
  MapPin,
  Anchor,
  Gear,
  Drop,
  Stack,
  Funnel,
  Wrench,
  Flame,
  CheckCircle,
  ShieldCheck,
  Clock,
  Globe,
  Compass,
} from "@phosphor-icons/react";
import { SITE } from "@/constants/testIds";
import { http } from "@/lib/http";
import { AuthProvider } from "@/lib/auth";
import LoginPage from "@/pages/LoginPage";
import SignupPage from "@/pages/SignupPage";
import ForgotPasswordPage from "@/pages/ForgotPasswordPage";
import ResetPasswordPage from "@/pages/ResetPasswordPage";
import MyQuotesPage from "@/pages/MyQuotesPage";
import AuthCallback from "@/pages/AuthCallback";

const NAV_LINKS = [
  { id: "home", label: "Home", testId: SITE.navLinkHome },
  { id: "about", label: "About", testId: SITE.navLinkAbout },
  { id: "services", label: "Services", testId: SITE.navLinkServices },
  { id: "case-studies", label: "Case Studies", testId: SITE.navLinkCases },
  { id: "contact", label: "Contact", testId: SITE.navLinkContact },
];

const SERVICES = [
  {
    icon: Gear,
    code: "01",
    name: "Separator Maintenance",
    desc: "Aftermarket and genuine spare parts for Alfa Laval, Westfalia and Mitsubishi separators. Reconditioned units, heatpac heaters and specialised tooling.",
    brands: ["Alfa Laval", "Westfalia", "Mitsubishi"],
  },
  {
    icon: Drop,
    code: "02",
    name: "Fresh Water Generator Service",
    desc: "Service and maintenance for JWP, DPU, APV, Sondex, Sasakura and Aqua series. Complete spares and refurbished units from 10–50 tons.",
    brands: ["JWP 26C", "DPU 36C", "Dolphin DS"],
  },
  {
    icon: Stack,
    code: "03",
    name: "Plate Heat Exchanger Service",
    desc: "Onboard servicing, regasketing, UV crack testing and refurbished units backed by a 12-month warranty across all major plate-pack brands.",
    brands: ["Alfa Laval", "APV SPX", "Kelvion", "Hisaka"],
  },
  {
    icon: Funnel,
    code: "04",
    name: "Fuel Oil & Lub Oil Filters",
    desc: "Manufacturing and supply of non-original replacement parts for Moatti and Boll & Kirch automatic filters. 12-month parts guarantee.",
    brands: ["Moatti", "Boll & Kirch"],
  },
  {
    icon: Wrench,
    code: "05",
    name: "Marine Pump Services",
    desc: "Volute casings, impellers, shafts, bearings and mechanical seals tested with original IMO ACE pumps before dispatch.",
    brands: ["Naniwa", "Shinko", "Heishin", "Teikoku", "IMO"],
  },
  {
    icon: Flame,
    code: "06",
    name: "Combustion Chamber Services",
    desc: "Locally fabricated combustion chambers, precision-supervised and tested on scrubber tops to restore satisfactory operation.",
    brands: ["India", "Singapore", "Dubai"],
  },
];

const CASE_STUDIES = [
  {
    tag: "Field Project",
    title: "Combustion chamber rebuild on a live scrubber",
    body:
      "Fabricated locally across our India, Singapore and Dubai facilities under close engineering supervision. Installed on the scrubber top, fully tested and returned to satisfactory operation.",
    image:
      "https://images.unsplash.com/photo-1655204903983-73007f15cb3e?auto=format&fit=crop&w=1600&q=80",
    stats: [
      { k: "Locations", v: "3" },
      { k: "Lead time", v: "Rapid" },
      { k: "Outcome", v: "100% test pass" },
    ],
  },
  {
    tag: "Spare Parts",
    title: "Filter spares with a 12-month guarantee",
    body:
      "Manufactured replacement parts for Moatti and Boll & Kirch automatic filters — supplied worldwide and backed by a 12-month parts guarantee, accepted by marine operators globally.",
    image:
      "https://images.unsplash.com/photo-1652837135894-cd1d7f74588a?auto=format&fit=crop&w=1600&q=80",
    stats: [
      { k: "Warranty", v: "12 months" },
      { k: "Coverage", v: "Worldwide ports" },
      { k: "Approval", v: "Customer-tested" },
    ],
  },
  {
    tag: "Refurbishment",
    title: "Fresh water generator refurbishment",
    body:
      "Complete refurbished JWP, DPU, APV and Sasakura units supplied in the 10–50 ton range. Ejector pumps, titanium plates and impeller shafts replaced to OEM standard.",
    image:
      "https://images.pexels.com/photos/18641968/pexels-photo-18641968.jpeg?auto=compress&cs=tinysrgb&w=1600&q=80",
    stats: [
      { k: "Capacity", v: "10–50 t" },
      { k: "Series", v: "JWP/DPU/APV" },
      { k: "Performance", v: "First-day spec" },
    ],
  },
];

const STATS = [
  { v: "1942", k: "Mitsubishi service heritage" },
  { v: "24/7", k: "Availability across ports" },
  { v: "12 mo", k: "Warranty on refurbs" },
  { v: "3", k: "Fabrication hubs" },
];

/* ---------------- NAV ---------------- */
function Nav() {
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 12);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const scrollTo = (id) => {
    setOpen(false);
    const el = document.getElementById(id);
    if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  return (
    <nav
      data-testid={SITE.navRoot}
      className={`fixed top-0 left-0 right-0 z-50 transition-all duration-300 ${
        scrolled
          ? "bg-white/80 backdrop-blur-xl border-b border-slate-200/60"
          : "bg-transparent"
      }`}
    >
      <div className="max-w-7xl mx-auto px-6 md:px-10 flex items-center justify-between h-16 md:h-20">
        <button
          data-testid={SITE.navLogo}
          onClick={() => scrollTo("home")}
          className="flex items-center gap-2.5 group"
          aria-label="Martek Marine home"
        >
          <span className="inline-flex items-center justify-center w-9 h-9 bg-[#0B111A] text-white">
            <Anchor size={18} weight="bold" />
          </span>
          <span className="mk-heading font-black text-[15px] tracking-tight text-[#0B111A]">
            MARTEK<span className="text-[#FF4F00]">·</span>MARINE
          </span>
        </button>

        <ul className="hidden md:flex items-center gap-8">
          {NAV_LINKS.map((l) => (
            <li key={l.id}>
              <button
                data-testid={l.testId}
                onClick={() => scrollTo(l.id)}
                className="mk-link mk-mono text-[12px] tracking-[0.18em] uppercase text-[#0B111A] hover:text-[#FF4F00] transition-colors"
              >
                {l.label}
              </button>
            </li>
          ))}
        </ul>

        <div className="hidden md:flex items-center">
          <button
            data-testid={SITE.navCtaQuote}
            onClick={() => scrollTo("quote")}
            className="group inline-flex items-center gap-2 bg-[#FF4F00] hover:bg-[#E64600] text-white px-5 py-3 mk-mono text-[11px] tracking-[0.2em] uppercase transition-colors"
          >
            Request a Quote
            <ArrowUpRight size={14} weight="bold" className="group-hover:translate-x-0.5 group-hover:-translate-y-0.5 transition-transform" />
          </button>
        </div>

        <button
          data-testid={SITE.navMobileToggle}
          aria-label="Toggle menu"
          onClick={() => setOpen((s) => !s)}
          className="md:hidden inline-flex items-center justify-center w-10 h-10 border border-[#0B111A] text-[#0B111A]"
        >
          {open ? <X size={18} weight="bold" /> : <List size={18} weight="bold" />}
        </button>
      </div>

      {/* Mobile panel */}
      {open && (
        <div
          data-testid={SITE.navMobilePanel}
          className="md:hidden bg-white border-t border-slate-200"
        >
          <ul className="px-6 py-6 flex flex-col gap-4">
            {NAV_LINKS.map((l) => (
              <li key={l.id}>
                <button
                  data-testid={`${l.testId}-mobile`}
                  onClick={() => scrollTo(l.id)}
                  className="mk-mono text-[12px] tracking-[0.2em] uppercase text-[#0B111A]"
                >
                  {l.label}
                </button>
              </li>
            ))}
            <li>
              <button
                data-testid={`${SITE.navCtaQuote}-mobile`}
                onClick={() => scrollTo("quote")}
                className="mt-2 inline-flex items-center gap-2 bg-[#FF4F00] text-white px-5 py-3 mk-mono text-[11px] tracking-[0.2em] uppercase"
              >
                Request a Quote
                <ArrowUpRight size={14} weight="bold" />
              </button>
            </li>
          </ul>
        </div>
      )}
    </nav>
  );
}

/* ---------------- HERO ---------------- */
function Hero() {
  return (
    <section
      id="home"
      data-testid={SITE.hero}
      className="relative min-h-[100svh] w-full overflow-hidden bg-[#0B111A] text-white mk-grain"
    >
      {/* Background image */}
      <img
        src="https://images.pexels.com/photos/9806482/pexels-photo-9806482.jpeg?auto=compress&cs=tinysrgb&w=2400&q=80"
        alt="Cargo ship at sea"
        className="absolute inset-0 w-full h-full object-cover opacity-90"
      />
      <div className="absolute inset-0 mk-hero-overlay" />

      {/* Top-right tech marker */}
      <div className="absolute top-24 right-6 md:right-10 hidden md:flex flex-col items-end gap-1 mk-mono text-[10px] tracking-[0.25em] uppercase text-white/70">
        <span>N · 19.0760°</span>
        <span>E · 72.8777°</span>
        <span className="text-[#FF4F00]">Mumbai · Singapore · Dubai</span>
      </div>

      <div className="relative z-10 max-w-7xl mx-auto px-6 md:px-10 pt-40 md:pt-48 pb-24 grid grid-cols-1 md:grid-cols-12 gap-10 items-end min-h-[100svh]">
        <div className="md:col-span-9">
          <p
            className="mk-mono text-[11px] tracking-[0.3em] uppercase text-[#FF4F00] mb-6 mk-reveal"
            style={{ animationDelay: "60ms" }}
          >
            ◢ Service · Spare Parts · Maintenance
          </p>
          <h1
            data-testid={SITE.heroTitle}
            className="mk-heading font-black uppercase text-[44px] leading-[0.92] sm:text-6xl md:text-7xl lg:text-[104px] lg:leading-[0.9] text-white mk-reveal"
            style={{ animationDelay: "140ms" }}
          >
            Marine engineering,
            <br />
            <span className="text-white/80">delivered to every</span>
            <br />
            <span className="text-[#FF4F00]">port on the map.</span>
          </h1>
          <p
            data-testid={SITE.heroSubtitle}
            className="mt-8 max-w-2xl text-base md:text-lg text-white/75 leading-relaxed mk-reveal"
            style={{ animationDelay: "260ms" }}
          >
            Martek Marine Services LLP supplies spare parts, ship stores and
            maintenance — supporting separators, fresh water generators, plate
            heat exchangers, filters, pumps and combustion chambers across the
            global fleet.
          </p>

          <div
            className="mt-10 flex flex-wrap items-center gap-4 mk-reveal"
            style={{ animationDelay: "380ms" }}
          >
            <a
              data-testid={SITE.heroCtaQuote}
              href="#quote"
              className="group inline-flex items-center gap-3 bg-[#FF4F00] hover:bg-[#E64600] text-white px-7 py-4 mk-mono text-[12px] tracking-[0.22em] uppercase transition-colors"
            >
              Request a Quote
              <ArrowRight
                size={16}
                weight="bold"
                className="group-hover:translate-x-1 transition-transform"
              />
            </a>
            <a
              data-testid={SITE.heroCtaServices}
              href="#services"
              className="inline-flex items-center gap-3 border border-white/40 hover:border-white text-white px-7 py-4 mk-mono text-[12px] tracking-[0.22em] uppercase transition-colors"
            >
              See Services
            </a>
          </div>
        </div>

        {/* Stats strip */}
        <div className="md:col-span-3 grid grid-cols-2 md:grid-cols-1 gap-4 md:gap-6 w-full">
          {STATS.slice(0, 3).map((s, i) => (
            <div
              key={i}
              className="border border-white/15 backdrop-blur-md bg-white/[0.04] p-5 md:p-6 mk-reveal"
              style={{ animationDelay: `${500 + i * 100}ms` }}
            >
              <div className="mk-heading text-3xl md:text-4xl font-black text-white">
                {s.v}
              </div>
              <div className="mk-mono text-[10px] tracking-[0.2em] uppercase text-white/60 mt-2">
                {s.k}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Marquee strip */}
      <div className="absolute bottom-0 left-0 right-0 border-t border-white/10 bg-[#0B111A]/70 backdrop-blur-md">
        <div className="overflow-hidden">
          <div className="mk-marquee flex whitespace-nowrap py-4">
            {Array.from({ length: 2 }).map((_, group) => (
              <div key={group} className="flex items-center gap-12 pr-12 mk-mono text-[11px] tracking-[0.3em] uppercase text-white/70">
                <span>◆ Alfa Laval</span>
                <span>◆ Westfalia</span>
                <span>◆ Mitsubishi Kakoki</span>
                <span>◆ JWP · DPU · APV · Sondex · Sasakura</span>
                <span>◆ Moatti · Boll & Kirch</span>
                <span>◆ IMO ACE · Shinko · Naniwa · Teikoku</span>
                <span>◆ Hisaka · Kelvion · Tranter · Vicarb</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}

/* ---------------- ABOUT ---------------- */
function About() {
  return (
    <section
      id="about"
      data-testid={SITE.about}
      className="bg-white py-24 md:py-32 lg:py-40"
    >
      <div className="max-w-7xl mx-auto px-6 md:px-10 grid grid-cols-1 md:grid-cols-12 gap-12 md:gap-16">
        <div className="md:col-span-5">
          <p className="mk-mono text-[11px] tracking-[0.3em] uppercase text-[#FF4F00] mb-4">
            ◢ About Martek Marine
          </p>
          <h2
            data-testid={SITE.aboutHeading}
            className="mk-heading text-5xl md:text-6xl lg:text-7xl font-black uppercase text-[#0B111A] leading-[0.95]"
          >
            Since
            <br />
            <span className="text-[#FF4F00]">2000.</span>
            <br />
            Still on call.
          </h2>
          <p className="mk-mono text-[11px] tracking-[0.25em] uppercase text-slate-500 mt-6">
            Service heritage rooted in Mitsubishi separators
          </p>
        </div>

        <div className="md:col-span-7 md:pt-4">
          <p className="text-lg md:text-xl leading-relaxed text-[#0B111A]">
            Martek Marine Services LLP is a marine services provider built
            around one belief — vessels never stop, and neither do we. We supply
            spare parts, ship stores and on-site maintenance to vessels
            operating across every major shipping lane.
          </p>
          <p className="mt-6 text-base md:text-lg leading-relaxed text-slate-600">
            With fabrication and service capabilities anchored in India,
            Singapore and Dubai, our engineers deliver to worldwide ports —
            with services tailored to system specifications to ensure
            first-day performance.
          </p>

          <div className="mt-12 grid grid-cols-2 gap-8">
            {[
              { icon: Clock, t: "24/7 Availability", d: "Seven days, twenty-four hours — every quay, every fleet." },
              { icon: ShieldCheck, t: "12-Month Warranty", d: "On refurbished plate heat exchangers and filter parts." },
              { icon: Globe, t: "Worldwide Delivery", d: "Spares and engineers dispatched to global ports." },
              { icon: Compass, t: "Engineered Precision", d: "Local fabrication to exact measurements and specs." },
            ].map((f, i) => (
              <div key={i} className="border-t border-slate-200 pt-5">
                <f.icon size={22} weight="bold" className="text-[#FF4F00] mb-3" />
                <div className="mk-heading font-bold text-[#0B111A] text-lg">
                  {f.t}
                </div>
                <p className="text-sm leading-relaxed text-slate-600 mt-1.5">
                  {f.d}
                </p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}

/* ---------------- SERVICES ---------------- */
function Services() {
  return (
    <section
      id="services"
      data-testid={SITE.services}
      className="bg-[#F4F4F5] py-24 md:py-32 lg:py-40"
    >
      <div className="max-w-7xl mx-auto px-6 md:px-10">
        <div className="grid grid-cols-1 md:grid-cols-12 gap-8 mb-16">
          <div className="md:col-span-7">
            <p className="mk-mono text-[11px] tracking-[0.3em] uppercase text-[#FF4F00] mb-4">
              ◢ Core Capabilities
            </p>
            <h2
              data-testid={SITE.servicesHeading}
              className="mk-heading text-4xl md:text-5xl lg:text-6xl font-black uppercase text-[#0B111A] leading-[0.95]"
            >
              Six disciplines.
              <br />
              One service contract.
            </h2>
          </div>
          <div className="md:col-span-5 md:pt-3 flex md:items-end">
            <p className="text-base md:text-lg text-slate-600 leading-relaxed">
              From separators that have run since 1942 to combustion chambers
              fabricated last week — our engineers cover the systems that keep
              your vessel commercially live.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3">
          {SERVICES.map((s, i) => {
            const Icon = s.icon;
            return (
              <article
                key={s.code}
                data-testid={`${SITE.serviceCard}-${s.code}`}
                className={`mk-service-card group bg-white p-8 md:p-10 border border-slate-200 ${
                  i % 3 !== 2 ? "lg:border-r-0" : ""
                } ${i < 3 ? "md:border-b-0 lg:border-b" : ""} ${
                  i === 1 ? "md:border-r-0 lg:border-r-0" : ""
                } hover:bg-white transition-colors flex flex-col min-h-[340px]`}
              >
                <div className="flex items-start justify-between mb-8">
                  <span className="mk-mono text-[11px] tracking-[0.2em] text-slate-400">
                    /{s.code}
                  </span>
                  <Icon
                    size={28}
                    weight="bold"
                    className="text-[#0B111A] group-hover:text-[#FF4F00] transition-colors"
                  />
                </div>
                <h3 className="mk-heading text-2xl md:text-[28px] font-bold text-[#0B111A] leading-tight mb-3">
                  {s.name}
                </h3>
                <p className="text-[15px] text-slate-600 leading-relaxed flex-1">
                  {s.desc}
                </p>
                <div className="flex flex-wrap gap-2 mt-6 pt-6 border-t border-slate-200">
                  {s.brands.map((b) => (
                    <span
                      key={b}
                      className="mk-mono text-[10px] tracking-[0.15em] uppercase text-slate-700 border border-slate-300 px-2 py-1"
                    >
                      {b}
                    </span>
                  ))}
                </div>
              </article>
            );
          })}
        </div>
      </div>
    </section>
  );
}

/* ---------------- CASE STUDIES ---------------- */
function CaseStudies() {
  return (
    <section
      id="case-studies"
      data-testid={SITE.cases}
      className="bg-white py-24 md:py-32 lg:py-40"
    >
      <div className="max-w-7xl mx-auto px-6 md:px-10">
        <div className="grid grid-cols-1 md:grid-cols-12 gap-8 mb-16">
          <div className="md:col-span-8">
            <p className="mk-mono text-[11px] tracking-[0.3em] uppercase text-[#FF4F00] mb-4">
              ◢ Field Record
            </p>
            <h2 className="mk-heading text-4xl md:text-5xl lg:text-6xl font-black uppercase text-[#0B111A] leading-[0.95]">
              Vessels back at sea.
              <br />
              <span className="text-slate-400">Engineered on land.</span>
            </h2>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 lg:gap-8">
          {CASE_STUDIES.map((c, i) => (
            <article
              key={i}
              data-testid={`${SITE.caseCard}-${i}`}
              className="mk-case-card group flex flex-col border border-slate-200 bg-white overflow-hidden"
            >
              <div className="relative aspect-[4/3] overflow-hidden bg-slate-100">
                <img
                  src={c.image}
                  alt={c.title}
                  className="mk-case-img absolute inset-0 w-full h-full object-cover"
                  loading="lazy"
                />
                <span className="absolute top-4 left-4 mk-mono text-[10px] tracking-[0.2em] uppercase bg-[#FF4F00] text-white px-2.5 py-1.5">
                  {c.tag}
                </span>
              </div>
              <div className="p-7 md:p-8 flex-1 flex flex-col">
                <h3 className="mk-heading text-xl md:text-2xl font-bold text-[#0B111A] leading-tight">
                  {c.title}
                </h3>
                <p className="text-[15px] text-slate-600 leading-relaxed mt-3 flex-1">
                  {c.body}
                </p>
                <div className="grid grid-cols-3 gap-3 mt-6 pt-6 border-t border-slate-200">
                  {c.stats.map((st) => (
                    <div key={st.k}>
                      <div className="mk-heading font-bold text-[#0B111A] text-base">
                        {st.v}
                      </div>
                      <div className="mk-mono text-[9px] tracking-[0.18em] uppercase text-slate-500 mt-1">
                        {st.k}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}

/* ---------------- QUOTE ---------------- */
function Quote() {
  const [form, setForm] = useState({
    name: "",
    company: "",
    email: "",
    phone: "",
    vessel: "",
    service: SERVICES[0].name,
    message: "",
  });
  const [status, setStatus] = useState({ submitting: false, success: false, error: "" });

  const setField = (k, v) => setForm((s) => ({ ...s, [k]: v }));

  const submit = async (e) => {
    e.preventDefault();

    // Client-side guard — normalize whitespace and catch empties even if
    // browser autofill bypassed HTML5 `required`.
    const trimmed = {
      name: form.name.trim(),
      company: form.company.trim(),
      email: form.email.trim(),
      phone: form.phone.trim(),
      vessel: form.vessel.trim(),
      service: form.service,
      message: form.message.trim(),
    };

    const FIELD_LABEL = {
      name: "Full name",
      email: "Email",
      service: "Service required",
      message: "Message about the part or service",
    };
    const emptyRequired = ["name", "email", "service", "message"].filter(
      (k) => !trimmed[k]
    );
    if (emptyRequired.length) {
      const missing = emptyRequired.map((k) => FIELD_LABEL[k]).join(", ");
      setStatus({
        submitting: false,
        success: false,
        error: `Please fill in: ${missing}.`,
      });
      toast.error(`Please fill in: ${missing}.`);
      return;
    }

    setStatus({ submitting: true, success: false, error: "" });
    try {
      const res = await http.post(`/quote`, trimmed);
      if (res.status === 201 || res.status === 200) {
        setStatus({ submitting: false, success: true, error: "" });
        toast.success("Quote request received. Our team will be in touch shortly.");
        setForm({
          name: "",
          company: "",
          email: "",
          phone: "",
          vessel: "",
          service: SERVICES[0].name,
          message: "",
        });
      }
    } catch (err) {
      // Try to turn Pydantic 422s into a human message that names the field.
      let msg = "Submission failed. Please verify your details and try again.";
      const detail = err?.response?.data?.detail;
      if (Array.isArray(detail) && detail.length) {
        const parts = detail.map((d) => {
          const field = Array.isArray(d.loc) ? d.loc[d.loc.length - 1] : null;
          const label = (field && FIELD_LABEL[field]) || field || "Field";
          const reason = d.msg || "is invalid";
          return `${label}: ${reason}`;
        });
        msg = parts.join(" · ");
      } else if (typeof detail === "string") {
        msg = detail;
      } else if (err?.message && !err.response) {
        msg = "Network error. Please check your connection and try again.";
      }
      setStatus({ submitting: false, success: false, error: msg });
      toast.error("Could not submit your quote request.");
    }
  };

  return (
    <section
      id="quote"
      data-testid={SITE.quote}
      className="bg-[#0B111A] text-white mk-grain py-24 md:py-32 lg:py-40 relative"
    >
      <div className="relative max-w-7xl mx-auto px-6 md:px-10 grid grid-cols-1 lg:grid-cols-12 gap-12 lg:gap-20">
        <div className="lg:col-span-5">
          <p className="mk-mono text-[11px] tracking-[0.3em] uppercase text-[#FF4F00] mb-4">
            ◢ Request a Quote
          </p>
          <h2 className="mk-heading text-4xl md:text-5xl lg:text-6xl font-black uppercase leading-[0.95]">
            Tell us the part.
            <br />
            <span className="text-white/70">We&apos;ll find it.</span>
          </h2>
          <p className="mt-6 text-white/70 leading-relaxed">
            Share your vessel, system and the issue you&apos;re facing. Our team
            responds with a quotation, lead time and the nearest port we can
            ship to.
          </p>
          <ul className="mt-10 space-y-4">
            {[
              "Aftermarket and genuine spares",
              "Refurbished units with 12-month warranty",
              "On-site engineers, worldwide ports",
              "First-day performance, guaranteed",
            ].map((t) => (
              <li key={t} className="flex items-start gap-3">
                <CheckCircle size={20} weight="fill" className="text-[#FF4F00] mt-0.5 shrink-0" />
                <span className="text-white/85">{t}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="lg:col-span-7">
          <form
            data-testid={SITE.quoteForm}
            onSubmit={submit}
            className="bg-white text-[#0B111A] p-7 md:p-10 border border-white/10"
          >
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              <div>
                <label className="mk-label" htmlFor="q-name">Full name *</label>
                <input
                  id="q-name"
                  data-testid={SITE.quoteName}
                  className="mk-field"
                  required
                  value={form.name}
                  onChange={(e) => setField("name", e.target.value)}
                  placeholder="e.g. Capt. R. Singh"
                />
              </div>
              <div>
                <label className="mk-label" htmlFor="q-company">Company</label>
                <input
                  id="q-company"
                  data-testid={SITE.quoteCompany}
                  className="mk-field"
                  value={form.company}
                  onChange={(e) => setField("company", e.target.value)}
                  placeholder="Fleet / Owner / Manager"
                />
              </div>
              <div>
                <label className="mk-label" htmlFor="q-email">Email *</label>
                <input
                  id="q-email"
                  type="email"
                  data-testid={SITE.quoteEmail}
                  className="mk-field"
                  required
                  value={form.email}
                  onChange={(e) => setField("email", e.target.value)}
                  placeholder="you@fleet.com"
                />
              </div>
              <div>
                <label className="mk-label" htmlFor="q-phone">Phone</label>
                <input
                  id="q-phone"
                  data-testid={SITE.quotePhone}
                  className="mk-field"
                  value={form.phone}
                  onChange={(e) => setField("phone", e.target.value)}
                  placeholder="+00 0000 000 000"
                />
              </div>
              <div>
                <label className="mk-label" htmlFor="q-vessel">Vessel / IMO</label>
                <input
                  id="q-vessel"
                  data-testid={SITE.quoteVessel}
                  className="mk-field"
                  value={form.vessel}
                  onChange={(e) => setField("vessel", e.target.value)}
                  placeholder="MV name or IMO no."
                />
              </div>
              <div>
                <label className="mk-label" htmlFor="q-service">Service required *</label>
                <select
                  id="q-service"
                  data-testid={SITE.quoteService}
                  className="mk-field"
                  required
                  value={form.service}
                  onChange={(e) => setField("service", e.target.value)}
                >
                  {SERVICES.map((s) => (
                    <option key={s.name} value={s.name}>
                      {s.name}
                    </option>
                  ))}
                  <option value="Other / Ship stores / Safety / Medicine">
                    Other / Ship stores / Safety / Medicine
                  </option>
                </select>
              </div>
            </div>

            <div className="mt-5">
              <label className="mk-label" htmlFor="q-message">
                Tell us about the part or service *
              </label>
              <textarea
                id="q-message"
                data-testid={SITE.quoteMessage}
                className="mk-field"
                required
                rows={5}
                value={form.message}
                onChange={(e) => setField("message", e.target.value)}
                placeholder="Brand, model, part numbers, issue description, delivery port…"
              />
            </div>

            <div className="mt-7 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
              <p className="mk-mono text-[10px] tracking-[0.2em] uppercase text-slate-500">
                We respond within one business day · Mumbai / Singapore / Dubai
              </p>
              <button
                type="submit"
                data-testid={SITE.quoteSubmit}
                disabled={status.submitting}
                className="group inline-flex items-center justify-center gap-3 bg-[#FF4F00] hover:bg-[#E64600] disabled:opacity-60 text-white px-7 py-4 mk-mono text-[12px] tracking-[0.22em] uppercase transition-colors"
              >
                {status.submitting ? "Sending…" : "Submit Request"}
                <ArrowRight size={16} weight="bold" className="group-hover:translate-x-1 transition-transform" />
              </button>
            </div>

            {status.success && (
              <div
                data-testid={SITE.quoteSuccess}
                className="mt-5 border border-emerald-500/40 bg-emerald-500/10 text-emerald-800 p-4 mk-mono text-[12px] tracking-[0.1em] uppercase"
              >
                ✓ Request submitted. Our team will reach out shortly.
              </div>
            )}
            {status.error && (
              <div
                data-testid={SITE.quoteError}
                className="mt-5 border border-red-500/50 bg-red-50 text-red-700 p-4 mk-mono text-[12px] tracking-[0.1em]"
              >
                {status.error}
              </div>
            )}
          </form>
        </div>
      </div>
    </section>
  );
}

/* ---------------- CONTACT ---------------- */
function Contact() {
  return (
    <section
      id="contact"
      data-testid={SITE.contact}
      className="bg-white py-24 md:py-32"
    >
      <div className="max-w-7xl mx-auto px-6 md:px-10 grid grid-cols-1 md:grid-cols-12 gap-10">
        <div className="md:col-span-5">
          <p className="mk-mono text-[11px] tracking-[0.3em] uppercase text-[#FF4F00] mb-4">
            ◢ Get in touch
          </p>
          <h2 className="mk-heading text-4xl md:text-5xl lg:text-6xl font-black uppercase text-[#0B111A] leading-[0.95]">
            We answer.
            <br />
            <span className="text-slate-400">Always.</span>
          </h2>
          <p className="mt-6 text-slate-600 leading-relaxed max-w-md">
            For quotations, technical support and emergency port calls — reach
            our team directly. We&apos;re available 24/7.
          </p>
        </div>

        <div className="md:col-span-7 grid grid-cols-1 sm:grid-cols-2 gap-5">
          <a
            data-testid={SITE.contactPhone}
            href="tel:+919769170311"
            className="group block border border-slate-200 p-7 hover:border-[#FF4F00] transition-colors"
          >
            <Phone size={22} weight="bold" className="text-[#FF4F00]" />
            <div className="mk-mono text-[10px] tracking-[0.2em] uppercase text-slate-500 mt-4">
              Phone — 24/7
            </div>
            <div className="mk-heading text-lg md:text-xl font-bold text-[#0B111A] mt-2">
              +91 97691 70311
            </div>
            <div className="mk-heading text-lg md:text-xl font-bold text-[#0B111A]">
              +91 91379 41860
            </div>
          </a>

          <a
            data-testid={SITE.contactEmail}
            href="mailto:info@martekmarineservices.com"
            className="group block border border-slate-200 p-7 hover:border-[#FF4F00] transition-colors"
          >
            <EnvelopeSimple size={22} weight="bold" className="text-[#FF4F00]" />
            <div className="mk-mono text-[10px] tracking-[0.2em] uppercase text-slate-500 mt-4">
              Email
            </div>
            <div className="mk-heading text-base md:text-lg font-bold text-[#0B111A] mt-2 break-all">
              info@martekmarineservices.com
            </div>
          </a>

          <div
            data-testid={SITE.contactLocations}
            className="sm:col-span-2 border border-slate-200 p-7"
          >
            <MapPin size={22} weight="bold" className="text-[#FF4F00]" />
            <div className="mk-mono text-[10px] tracking-[0.2em] uppercase text-slate-500 mt-4">
              Fabrication & Service Hubs
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-6 mt-4">
              {["India", "Singapore", "Dubai"].map((loc) => (
                <div key={loc}>
                  <div className="mk-heading text-xl font-bold text-[#0B111A]">
                    {loc}
                  </div>
                  <div className="mk-mono text-[10px] tracking-[0.2em] uppercase text-slate-500 mt-1">
                    Delivery to worldwide ports
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

/* ---------------- FOOTER ---------------- */
function Footer() {
  return (
    <footer
      data-testid={SITE.footer}
      className="bg-[#0B111A] text-white mk-grain relative"
    >
      <div className="relative max-w-7xl mx-auto px-6 md:px-10 py-20 md:py-28 grid grid-cols-1 md:grid-cols-12 gap-10">
        <div className="md:col-span-5">
          <div className="flex items-center gap-3">
            <span className="inline-flex items-center justify-center w-10 h-10 bg-[#FF4F00] text-white">
              <Anchor size={20} weight="bold" />
            </span>
            <span className="mk-heading font-black text-lg tracking-tight">
              MARTEK<span className="text-[#FF4F00]">·</span>MARINE
            </span>
          </div>
          <p className="mt-6 text-white/70 max-w-md leading-relaxed">
            Spare parts, ship stores and on-site maintenance — delivered to
            ports worldwide. Engineered for first-day performance.
          </p>
          <p className="mt-8 mk-mono text-[10px] tracking-[0.25em] uppercase text-white/40">
            &ldquo;Alfa Laval and Westfalia separator parts at reasonable prices.&rdquo;
          </p>
        </div>

        <div className="md:col-span-3">
          <div className="mk-mono text-[10px] tracking-[0.25em] uppercase text-white/40 mb-4">
            Navigate
          </div>
          <ul className="space-y-3">
            {NAV_LINKS.map((l) => (
              <li key={l.id}>
                <a
                  href={`#${l.id}`}
                  className="mk-link text-white/85 hover:text-white"
                >
                  {l.label}
                </a>
              </li>
            ))}
            <li>
              <a href="#quote" className="mk-link text-white/85 hover:text-white">
                Request a Quote
              </a>
            </li>
          </ul>
        </div>

        <div className="md:col-span-4">
          <div className="mk-mono text-[10px] tracking-[0.25em] uppercase text-white/40 mb-4">
            Contact
          </div>
          <ul className="space-y-3 text-white/85">
            <li className="flex items-start gap-3">
              <Phone size={16} weight="bold" className="text-[#FF4F00] mt-1" />
              <div>
                <div>+91 97691 70311</div>
                <div>+91 91379 41860</div>
              </div>
            </li>
            <li className="flex items-start gap-3">
              <EnvelopeSimple size={16} weight="bold" className="text-[#FF4F00] mt-1" />
              <a
                href="mailto:info@martekmarineservices.com"
                className="mk-link break-all"
              >
                info@martekmarineservices.com
              </a>
            </li>
            <li className="flex items-start gap-3">
              <MapPin size={16} weight="bold" className="text-[#FF4F00] mt-1" />
              <span>India · Singapore · Dubai</span>
            </li>
          </ul>
        </div>
      </div>

      <div className="border-t border-white/10">
        <div className="max-w-7xl mx-auto px-6 md:px-10 py-6 flex flex-col md:flex-row items-start md:items-center justify-between gap-3">
          <p
            data-testid={SITE.footerCopy}
            className="mk-mono text-[10px] tracking-[0.25em] uppercase text-white/50"
          >
            © {new Date().getFullYear()} Martek Marine Services LLP. All rights reserved.
          </p>
          <p className="mk-mono text-[10px] tracking-[0.25em] uppercase text-white/40">
            Service · Spare Parts · Maintenance
          </p>
        </div>
      </div>
    </footer>
  );
}

/* ---------------- PAGE ---------------- */
function Site() {
  return (
    <div className="bg-white text-[#0B111A] min-h-screen">
      <Toaster position="bottom-right" richColors />
      <Nav />
      <Hero />
      <About />
      <Services />
      <CaseStudies />
      <Quote />
      <Contact />
      <Footer />
    </div>
  );
}

function App() {
  return (
    <div className="App">
      <BrowserRouter>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </BrowserRouter>
    </div>
  );
}

function AppRoutes() {
  // CRITICAL: detect OAuth callback fragment synchronously during render
  // (before any Route mounts), so we never race against ProtectedRoute checks.
  const location = useLocation();
  if (location.hash && location.hash.includes("session_id=")) {
    return <AuthCallback />;
  }
  return (
    <Routes>
      <Route path="/" element={<Site />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/signup" element={<SignupPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      <Route path="/reset-password" element={<ResetPasswordPage />} />
      <Route path="/my-quotes" element={<MyQuotesPage />} />
      <Route path="/auth/callback" element={<AuthCallback />} />
    </Routes>
  );
}

export default App;
