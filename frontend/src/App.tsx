import { useEffect, useState } from 'react'
import { api, getToken, setToken, type User } from './api'
import AuthPage from './components/AuthPage'
import Dashboard from './components/Dashboard'

export default function App() {
  const [user, setUser] = useState<User | null>(null)
  const [checking, setChecking] = useState(() => getToken() !== null)

  // Se já houver um token guardado, confirma-o junto da API.
  useEffect(() => {
    if (!getToken()) return
    api
      .me()
      .then(setUser)
      .catch(() => setToken(null))
      .finally(() => setChecking(false))
  }, [])

  function logout() {
    setToken(null)
    setUser(null)
  }

  if (checking) return <div className="center muted">A carregar…</div>
  if (!user) return <AuthPage onAuthenticated={setUser} />
  return <Dashboard user={user} onLogout={logout} />
}
