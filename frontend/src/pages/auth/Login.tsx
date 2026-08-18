import { useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { ArrowLeft, KeyRound, Mail, ShieldCheck } from 'lucide-react'
import { AuthLayout } from '@/layouts/AuthLayout'
import { useAuth } from '@/contexts/AuthContext'
import { ApiError, authApi } from '@/api'

type Step = 'choose' | 'email' | 'code'

function GoogleIcon() {
  return (
    <svg className="h-4 w-4" viewBox="0 0 24 24">
      <path fill="#4285F4" d="M23.52 12.27c0-.85-.08-1.67-.22-2.45H12v4.64h6.47a5.54 5.54 0 0 1-2.4 3.63v3h3.87c2.27-2.09 3.58-5.17 3.58-8.82Z" />
      <path fill="#34A853" d="M12 24c3.24 0 5.96-1.07 7.94-2.91l-3.87-3c-1.08.72-2.46 1.15-4.07 1.15-3.13 0-5.78-2.11-6.73-4.95H1.27v3.1A12 12 0 0 0 12 24Z" />
      <path fill="#FBBC05" d="M5.27 14.29a7.2 7.2 0 0 1 0-4.58v-3.1H1.27a12 12 0 0 0 0 10.78l4-3.1Z" />
      <path fill="#EA4335" d="M12 4.75c1.76 0 3.35.6 4.6 1.8l3.44-3.44C17.95 1.19 15.24 0 12 0A12 12 0 0 0 1.27 6.61l4 3.1C6.22 6.86 8.87 4.75 12 4.75Z" />
    </svg>
  )
}

function MicrosoftIcon() {
  return (
    <svg className="h-4 w-4" viewBox="0 0 23 23">
      <path fill="#f35325" d="M1 1h10v10H1z" />
      <path fill="#81bc06" d="M12 1h10v10H12z" />
      <path fill="#05a6f0" d="M1 12h10v10H1z" />
      <path fill="#ffba08" d="M12 12h10v10H12z" />
    </svg>
  )
}

export default function Login() {
  const [step, setStep] = useState<Step>('choose')
  const [email, setEmail] = useState('')
  const [code, setCode] = useState('')
  const [devCode, setDevCode] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const { login, loginAsDemo } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const from = (location.state as { from?: Location })?.from?.pathname || '/citizen'

  async function handleSendCode() {
    if (!email.trim()) return
    setIsSubmitting(true)
    setError(null)
    try {
      const res = await authApi.requestMagicLink({ email })
      setDevCode(res.code ?? null)
    } catch {
      // Backend not reachable yet — simulate a mock code so the flow stays demoable.
      setDevCode(String(Math.floor(100000 + Math.random() * 900000)))
    } finally {
      setIsSubmitting(false)
      setStep('code')
    }
  }

  async function handleVerifyCode() {
    if (code.trim().length !== 6) return
    setIsSubmitting(true)
    setError(null)
    try {
      const res = await authApi.verifyMagicLink({ email, code })
      login(res.user, res.token)
      navigate(from, { replace: true })
    } catch (err) {
      // Only fall back to demo mode when the backend itself is unreachable
      // (no `status` on the error) -- a real 401 for a wrong/expired code
      // must surface to the user, not silently pretend success.
      const status = err instanceof ApiError ? err.status : undefined
      if (status === undefined) {
        if (!devCode || code === devCode) {
          loginAsDemo('citizen')
          navigate(from, { replace: true })
        } else {
          setError('That code doesn’t match. Check the demo code above and try again.')
        }
      } else {
        setError(err instanceof Error ? err.message : 'Verification failed. Please try again.')
      }
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <AuthLayout
      title="Welcome to CivicPulse AI"
      subtitle="Make your city better, one report at a time."
    >
      {step === 'choose' && (
        <div className="space-y-3">
          <button type="button" className="btn-secondary w-full">
            <GoogleIcon />
            Continue with Google
          </button>
          <button type="button" className="btn-secondary w-full">
            <MicrosoftIcon />
            Continue with Microsoft
          </button>

          <div className="relative py-2 text-center">
            <div className="absolute inset-0 flex items-center">
              <div className="w-full border-t border-gray-200 dark:border-gray-700" />
            </div>
            <span className="relative bg-white px-3 text-xs font-medium uppercase tracking-wide text-gray-400 dark:bg-gray-900/70 dark:text-gray-500 dark:backdrop-blur-md">
              OR
            </span>
          </div>

          <button
            type="button"
            onClick={() => setStep('email')}
            className="btn-primary w-full"
          >
            <Mail className="h-4 w-4" />
            Continue with Email
          </button>

          <div className="border-t border-dashed border-gray-200 pt-4 text-center dark:border-gray-700">
            <p className="mb-2 text-xs font-medium text-gray-400 dark:text-gray-500">Demo shortcuts (hackathon judges)</p>
            <div className="flex flex-wrap justify-center gap-2">
              <button className="btn-ghost text-xs" onClick={() => { loginAsDemo('citizen'); navigate('/citizen') }}>
                Citizen
              </button>
              <button className="btn-ghost text-xs" onClick={() => { loginAsDemo('officer'); navigate('/officer') }}>
                Officer
              </button>
              <button className="btn-ghost text-xs" onClick={() => { loginAsDemo('admin'); navigate('/admin') }}>
                Admin
              </button>
            </div>
          </div>
        </div>
      )}

      {step === 'email' && (
        <form
          className="space-y-4"
          onSubmit={(e) => {
            e.preventDefault()
            handleSendCode()
          }}
        >
          <button
            type="button"
            onClick={() => setStep('choose')}
            className="btn-ghost -ml-2 gap-1 px-2 text-xs"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> Back
          </button>
          <div>
            <label htmlFor="email" className="mb-1.5 block text-sm font-medium text-gray-700 dark:text-gray-200">
              Email address
            </label>
            <input
              id="email"
              type="email"
              required
              autoFocus
              placeholder="you@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="input"
            />
          </div>
          <button type="submit" disabled={isSubmitting} className="btn-primary w-full">
            {isSubmitting ? 'Sending…' : 'Send login code'}
          </button>
        </form>
      )}

      {step === 'code' && (
        <form
          className="space-y-4"
          onSubmit={(e) => {
            e.preventDefault()
            handleVerifyCode()
          }}
        >
          <button
            type="button"
            onClick={() => setStep('email')}
            className="btn-ghost -ml-2 gap-1 px-2 text-xs"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> Back
          </button>

          {devCode && (
            <div className="flex items-start gap-2 rounded-xl border border-brand-200 bg-brand-50 p-3 text-xs text-brand-800 dark:border-brand-800/60 dark:bg-gradient-to-br dark:from-brand-950/40 dark:via-gray-900/60 dark:to-blue-950/30 dark:text-brand-200">
              <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0" />
              <div>
                <p className="font-semibold">Demo mode: your login code will appear here</p>
                <p className="mt-0.5">
                  Your code is <span className="font-mono text-sm font-bold">{devCode}</span>
                </p>
              </div>
            </div>
          )}

          <div>
            <label htmlFor="code" className="mb-1.5 block text-sm font-medium text-gray-700 dark:text-gray-200">
              6-digit code sent to {email}
            </label>
            <div className="relative">
              <KeyRound className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
              <input
                id="code"
                type="text"
                inputMode="numeric"
                maxLength={6}
                required
                autoFocus
                placeholder="123456"
                value={code}
                onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))}
                className="input pl-10 tracking-[0.4em]"
              />
            </div>
          </div>

          {error && <p className="text-sm text-status-critical">{error}</p>}

          <button type="submit" disabled={isSubmitting} className="btn-primary w-full">
            {isSubmitting ? 'Verifying…' : 'Verify & Continue'}
          </button>
        </form>
      )}
    </AuthLayout>
  )
}
