import { Link } from 'react-router-dom'
import {
  Activity,
  BarChart3,
  Camera,
  CheckCircle2,
  ChevronRight,
  MapPin,
  MessageCircleMore,
  Route,
  Sparkles,
  TrendingUp,
} from 'lucide-react'
import { Logo } from '@/components/Logo'

const HOW_IT_WORKS = [
  {
    step: '01',
    title: 'Report',
    description: 'Describe the issue in seconds — add a photo and your location. No forms, no friction.',
    icon: Camera,
  },
  {
    step: '02',
    title: 'AI Classifies & Routes',
    description: 'CivicPulse AI reads the report, assigns priority, and routes it to the right department instantly.',
    icon: Sparkles,
  },
  {
    step: '03',
    title: 'Officer Resolves',
    description: 'Field officers get an SLA-driven queue with navigation, updates, and photo evidence capture.',
    icon: Route,
  },
  {
    step: '04',
    title: 'Track & Confirm',
    description: 'Citizens follow live status updates and confirm the fix — closing the loop transparently.',
    icon: CheckCircle2,
  },
]

const FEATURES = [
  {
    title: 'AI-Powered Reporting',
    description:
      'Just describe the problem in plain language. Our AI extracts category, severity, and department automatically — citizens confirm before it is submitted.',
    icon: Sparkles,
  },
  {
    title: 'Smart Assignment',
    description:
      'Reports are routed to the right department and nearest available officer based on location, workload, and urgency.',
    icon: Route,
  },
  {
    title: 'Resolution Tracking',
    description:
      'A transparent, real-time timeline from Reported to Resolved — with SLA countdowns so nothing falls through the cracks.',
    icon: Activity,
  },
  {
    title: 'CivicAI',
    description:
      'A conversational assistant that answers civic questions instantly, in plain language, sourced from your city\'s knowledge base.',
    icon: MessageCircleMore,
  },
  {
    title: 'Predictive Insights',
    description:
      'City leaders get AI-generated insights — emerging hotspots, department trends, and proactive recommendations.',
    icon: TrendingUp,
  },
]

export default function Landing() {
  return (
    <div className="min-h-screen bg-white dark:bg-gray-950">
      {/* Nav */}
      <header className="sticky top-0 z-30 border-b border-gray-100 bg-white/90 backdrop-blur dark:border-white/10 dark:bg-gray-950/80">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6">
          <Logo />
          <div className="flex items-center gap-2">
            <Link to="/login" className="btn-ghost">
              Log in
            </Link>
            <Link to="/login" className="btn-primary !px-4 !py-2 text-sm">
              Get Started
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden bg-gradient-to-b from-brand-50 via-white to-white px-4 py-20 dark:bg-gradient-to-br dark:from-brand-950/40 dark:via-gray-900/60 dark:to-blue-950/30 sm:px-6 sm:py-28">
        <div
          aria-hidden
          className="pointer-events-none absolute -top-24 right-0 h-96 w-96 rounded-full bg-brand-200/30 blur-3xl"
        />
        <div className="relative mx-auto max-w-3xl text-center">
          <span className="badge mx-auto mb-5 w-fit bg-brand-50 text-brand-700 ring-1 ring-inset ring-brand-200 dark:bg-brand-950/40 dark:text-brand-300">
            <Sparkles className="h-3 w-3" /> Now with AI-powered civic reporting
          </span>
          <h1 className="text-4xl font-extrabold tracking-tight text-gray-900 dark:bg-gradient-to-r dark:from-brand-300 dark:to-teal-400 dark:bg-clip-text dark:text-transparent sm:text-6xl">
            Make Your City Smarter.
          </h1>
          <p className="mx-auto mt-5 max-w-xl text-lg text-gray-500 dark:text-gray-300">
            CivicPulse AI turns citizen reports into intelligent, trackable government action.
          </p>
          <div className="mt-9 flex flex-col items-center justify-center gap-3 sm:flex-row">
            <Link to="/login" className="btn-primary w-full sm:w-auto">
              Report an Issue <ChevronRight className="h-4 w-4" />
            </Link>
            <Link to="/login" className="btn-secondary w-full sm:w-auto">
              Explore Civic Intelligence
            </Link>
          </div>
        </div>
      </section>

      {/* How it works */}
      <section className="mx-auto max-w-6xl px-4 py-20 sm:px-6">
        <SectionHeading eyebrow="How It Works" title="From report to resolution, fully tracked" />
        <div className="mt-12 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {HOW_IT_WORKS.map((item) => (
            <div key={item.step} className="card relative">
              <span className="absolute right-5 top-5 text-3xl font-extrabold text-gray-100">{item.step}</span>
              <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-50 text-brand-600 dark:bg-brand-950/40 dark:text-brand-400">
                <item.icon className="h-5 w-5" />
              </span>
              <p className="mt-4 text-base font-semibold text-gray-900 dark:text-white">{item.title}</p>
              <p className="mt-2 text-sm leading-relaxed text-gray-500 dark:text-gray-300">{item.description}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Features */}
      <section className="bg-gray-50 px-4 py-20 dark:bg-white/5 sm:px-6">
        <div className="mx-auto max-w-6xl">
          <SectionHeading eyebrow="Platform" title="Everything a modern civic team needs" />
          <div className="mt-12 grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((f) => (
              <div key={f.title} className="card">
                <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-600 text-white">
                  <f.icon className="h-5 w-5" />
                </span>
                <p className="mt-4 text-base font-semibold text-gray-900 dark:text-white">{f.title}</p>
                <p className="mt-2 text-sm leading-relaxed text-gray-500 dark:text-gray-300">{f.description}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="px-4 py-20 sm:px-6">
        <div className="mx-auto flex max-w-4xl flex-col items-center gap-6 rounded-xl2 bg-gradient-to-br from-brand-600 to-brand-700 px-8 py-14 text-center text-white shadow-card">
          <MapPin className="h-8 w-8 text-brand-100" />
          <h2 className="text-2xl font-bold sm:text-3xl">Ready to report, resolve, and improve?</h2>
          <p className="max-w-md text-brand-50/90">
            Join citizens and city teams already using CivicPulse AI to close the loop on civic issues.
          </p>
          <Link to="/login" className="btn-secondary !bg-white !text-brand-700">
            Get Started Free <ChevronRight className="h-4 w-4" />
          </Link>
        </div>
      </section>

      <footer className="border-t border-gray-100 px-4 py-8 dark:border-white/10 sm:px-6">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-4 text-sm text-gray-400 dark:text-gray-500 sm:flex-row">
          <Logo size="sm" />
          <p>Report. Resolve. Improve.</p>
        </div>
      </footer>
    </div>
  )
}

function SectionHeading({ eyebrow, title }: { eyebrow: string; title: string }) {
  return (
    <div className="mx-auto max-w-2xl text-center">
      <p className="text-sm font-semibold uppercase tracking-wide text-brand-600">{eyebrow}</p>
      <h2 className="mt-2 text-3xl font-bold text-gray-900 dark:text-white">{title}</h2>
    </div>
  )
}
