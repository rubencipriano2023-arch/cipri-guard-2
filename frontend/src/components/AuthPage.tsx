import { useState, type ChangeEvent, type FormEvent } from 'react'
import { api, type User } from '../api'
import Logo from './Logo'

interface Props {
  onAuthenticated: (user: User) => void
}

export default function AuthPage({ onAuthenticated }: Props) {
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [form, setForm] = useState({ organization_name: '', full_name: '', email: '', password: '' })
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const set = (field: keyof typeof form) => (e: ChangeEvent<HTMLInputElement>) =>
    setForm({ ...form, [field]: e.target.value })

  async function submit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    setBusy(true)
    try {
      if (mode === 'register') await api.register(form)
      await api.login(form.email, form.password)
      onAuthenticated(await api.me())
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro inesperado.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="auth">
      <form className="card auth-card" onSubmit={submit}>
        <Logo />
        <p className="muted">Segurança para produtos conectados, drones e robôs.</p>

        {mode === 'register' && (
          <>
            <label>
              Empresa
              <input value={form.organization_name} onChange={set('organization_name')} required minLength={2} />
            </label>
            <label>
              Nome
              <input value={form.full_name} onChange={set('full_name')} required minLength={2} />
            </label>
          </>
        )}
        <label>
          Email
          <input type="email" value={form.email} onChange={set('email')} required autoComplete="email" />
        </label>
        <label>
          Palavra-passe
          <input
            type="password"
            value={form.password}
            onChange={set('password')}
            required
            minLength={mode === 'register' ? 10 : 1}
            autoComplete={mode === 'register' ? 'new-password' : 'current-password'}
          />
        </label>

        {error && <div className="error">{error}</div>}

        <button className="primary" disabled={busy}>
          {busy ? 'Aguarda…' : mode === 'login' ? 'Entrar' : 'Criar conta'}
        </button>
        <button
          type="button"
          className="link"
          onClick={() => {
            setMode(mode === 'login' ? 'register' : 'login')
            setError(null)
          }}
        >
          {mode === 'login' ? 'Ainda não tens conta? Regista a tua empresa' : 'Já tens conta? Entra'}
        </button>
      </form>
    </div>
  )
}
