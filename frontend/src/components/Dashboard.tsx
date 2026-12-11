import { useCallback, useEffect, useState, type FormEvent } from 'react'
import {
  api,
  type Alert,
  type AlertStatus,
  type Asset,
  type AssetKind,
  type Criticality,
  type Severity,
  type Summary,
  type User,
} from '../api'
import AssetDetail from './AssetDetail'
import Logo from './Logo'

const KIND_LABEL: Record<AssetKind, string> = {
  product: 'Produto',
  device: 'Dispositivo',
  drone: 'Drone',
  robot: 'Robô',
  service: 'Serviço',
}
const SEVERITY_LABEL: Record<Severity, string> = {
  info: 'Info',
  low: 'Baixa',
  medium: 'Média',
  high: 'Alta',
  critical: 'Crítica',
}
const STATUS_LABEL: Record<AlertStatus, string> = {
  open: 'Aberto',
  acknowledged: 'Em análise',
  resolved: 'Resolvido',
}
const CRITICALITY_LABEL: Record<Criticality, string> = {
  low: 'Baixa',
  medium: 'Média',
  high: 'Alta',
  critical: 'Crítica',
}

interface Props {
  user: User
  onLogout: () => void
}

function fetchAll(): Promise<[Summary, Asset[], Alert[]]> {
  return Promise.all([api.summary(), api.listAssets(), api.listAlerts()])
}

export default function Dashboard({ user, onLogout }: Props) {
  const [summary, setSummary] = useState<Summary | null>(null)
  const [assets, setAssets] = useState<Asset[]>([])
  const [alerts, setAlerts] = useState<Alert[]>([])
  const [error, setError] = useState<string | null>(null)
  const [selected, setSelected] = useState<Asset | null>(null)

  const apply = useCallback(([s, a, al]: [Summary, Asset[], Alert[]]) => {
    setSummary(s)
    setAssets(a)
    setAlerts(al)
    setError(null)
  }, [])

  const fail = useCallback((err: unknown) => {
    setError(err instanceof Error ? err.message : 'Erro ao carregar dados.')
  }, [])

  const reload = useCallback(() => fetchAll().then(apply).catch(fail), [apply, fail])

  useEffect(() => {
    fetchAll().then(apply).catch(fail)
  }, [apply, fail])

  async function run(action: () => Promise<unknown>) {
    try {
      await action()
      await reload()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro inesperado.')
    }
  }

  const assetName = (id: string | null) => assets.find((a) => a.id === id)?.name ?? '—'
  const canManage = user.role === 'owner' || user.role === 'admin'

  return (
    <div className="layout">
      <header className="topbar">
        <Logo />
        <div className="topbar-user">
          <span className="muted">
            {user.full_name} · {user.role}
          </span>
          <button className="ghost" onClick={onLogout}>
            Sair
          </button>
        </div>
      </header>

      <main className="content">
        {selected ? (
          <AssetDetail
            asset={selected}
            onBack={() => {
              setSelected(null)
              void reload()
            }}
          />
        ) : (
        <>
        {error && <div className="error">{error}</div>}

        <section className="stats">
          <Stat label="Ativos protegidos" value={summary?.total_assets} />
          <Stat label="Alertas abertos" value={summary?.open_alerts} tone={summary?.open_alerts ? 'warn' : 'ok'} />
          <Stat
            label="Críticos ou altos"
            value={(summary?.open_alerts_by_severity.critical ?? 0) + (summary?.open_alerts_by_severity.high ?? 0)}
            tone="danger"
          />
        </section>

        <div className="grid">
          <section className="card">
            <h2>Ativos</h2>
            <NewAssetForm onCreate={(data) => run(() => api.createAsset(data))} />
            <table>
              <thead>
                <tr>
                  <th>Nome</th>
                  <th>Tipo</th>
                  <th>Versão</th>
                  <th>Criticidade</th>
                  {canManage && <th />}
                </tr>
              </thead>
              <tbody>
                {assets.length === 0 && (
                  <tr>
                    <td colSpan={5} className="muted">
                      Ainda não há ativos. Acrescenta o primeiro produto, drone ou robô.
                    </td>
                  </tr>
                )}
                {assets.map((a) => (
                  <tr key={a.id}>
                    <td>
                      <button className="link name-link" onClick={() => setSelected(a)}>
                        {a.name}
                      </button>
                    </td>
                    <td>{KIND_LABEL[a.kind]}</td>
                    <td className="mono">{a.version ?? '—'}</td>
                    <td>
                      <span className={`pill sev-${a.criticality}`}>{CRITICALITY_LABEL[a.criticality]}</span>
                    </td>
                    {canManage && (
                      <td>
                        <button className="icon" title="Apagar" onClick={() => run(() => api.deleteAsset(a.id))}>
                          ×
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          <section className="card">
            <h2>Alertas</h2>
            <NewAlertForm assets={assets} onCreate={(data) => run(() => api.createAlert(data))} />
            <ul className="alerts">
              {alerts.length === 0 && <li className="muted">Sem alertas. Tudo calmo por agora.</li>}
              {alerts.map((al) => (
                <li key={al.id} className={`alert status-${al.status}`}>
                  <span className={`pill sev-${al.severity}`}>{SEVERITY_LABEL[al.severity]}</span>
                  <div className="alert-body">
                    <b>{al.title}</b>
                    <span className="muted small">
                      {assetName(al.asset_id)} · {new Date(al.created_at).toLocaleString('pt-PT')}
                    </span>
                  </div>
                  <select
                    value={al.status}
                    onChange={(e) => run(() => api.setAlertStatus(al.id, e.target.value as AlertStatus))}
                    aria-label="Estado do alerta"
                  >
                    {Object.entries(STATUS_LABEL).map(([value, label]) => (
                      <option key={value} value={value}>
                        {label}
                      </option>
                    ))}
                  </select>
                </li>
              ))}
            </ul>
          </section>
        </div>
        </>
        )}
      </main>
    </div>
  )
}

function Stat({ label, value, tone = 'neutral' }: { label: string; value?: number; tone?: string }) {
  return (
    <div className={`card stat tone-${tone}`}>
      <span className="stat-value">{value ?? '…'}</span>
      <span className="muted">{label}</span>
    </div>
  )
}

function NewAssetForm({ onCreate }: { onCreate: (data: Partial<Asset>) => Promise<void> }) {
  const [name, setName] = useState('')
  const [kind, setKind] = useState<AssetKind>('product')
  const [version, setVersion] = useState('')
  const [criticality, setCriticality] = useState<Criticality>('medium')

  async function submit(e: FormEvent) {
    e.preventDefault()
    await onCreate({ name, kind, version: version || null, criticality })
    setName('')
    setVersion('')
  }

  return (
    <form className="inline-form" onSubmit={submit}>
      <input placeholder="Nome do ativo" value={name} onChange={(e) => setName(e.target.value)} required />
      <select value={kind} onChange={(e) => setKind(e.target.value as AssetKind)}>
        {Object.entries(KIND_LABEL).map(([v, l]) => (
          <option key={v} value={v}>
            {l}
          </option>
        ))}
      </select>
      <input placeholder="Versão" value={version} onChange={(e) => setVersion(e.target.value)} className="narrow" />
      <select value={criticality} onChange={(e) => setCriticality(e.target.value as Criticality)}>
        {Object.entries(CRITICALITY_LABEL).map(([v, l]) => (
          <option key={v} value={v}>
            {l}
          </option>
        ))}
      </select>
      <button className="primary">Adicionar</button>
    </form>
  )
}

function NewAlertForm({
  assets,
  onCreate,
}: {
  assets: Asset[]
  onCreate: (data: { title: string; severity: Severity; asset_id: string | null }) => Promise<void>
}) {
  const [title, setTitle] = useState('')
  const [severity, setSeverity] = useState<Severity>('medium')
  const [assetId, setAssetId] = useState('')

  async function submit(e: FormEvent) {
    e.preventDefault()
    await onCreate({ title, severity, asset_id: assetId || null })
    setTitle('')
  }

  return (
    <form className="inline-form" onSubmit={submit}>
      <input placeholder="O que aconteceu?" value={title} onChange={(e) => setTitle(e.target.value)} required />
      <select value={severity} onChange={(e) => setSeverity(e.target.value as Severity)}>
        {Object.entries(SEVERITY_LABEL).map(([v, l]) => (
          <option key={v} value={v}>
            {l}
          </option>
        ))}
      </select>
      <select value={assetId} onChange={(e) => setAssetId(e.target.value)}>
        <option value="">Sem ativo</option>
        {assets.map((a) => (
          <option key={a.id} value={a.id}>
            {a.name}
          </option>
        ))}
      </select>
      <button className="primary">Criar alerta</button>
    </form>
  )
}
