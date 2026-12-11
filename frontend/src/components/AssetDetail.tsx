import { useCallback, useEffect, useState, type ChangeEvent } from 'react'
import {
  api,
  type Asset,
  type Component,
  type CraDraft,
  type Finding,
  type FindingStatus,
  type ScanResult,
} from '../api'

const STATUS_LABEL: Record<FindingStatus, string> = {
  to_review: 'Por avaliar',
  affected: 'Afeta o produto',
  not_affected: 'Não afeta',
  fixed: 'Corrigida',
}

interface Props {
  asset: Asset
  onBack: () => void
}

function cvssClass(score: number | null): string {
  if (score === null) return 'sev-info'
  if (score >= 9) return 'sev-critical'
  if (score >= 7) return 'sev-high'
  if (score >= 4) return 'sev-medium'
  return 'sev-low'
}

function fmt(date: string | null): string {
  return date ? new Date(date).toLocaleString('pt-PT') : '—'
}

export default function AssetDetail({ asset, onBack }: Props) {
  const [components, setComponents] = useState<Component[]>([])
  const [findings, setFindings] = useState<Finding[]>([])
  const [message, setMessage] = useState<string | null>(null)
  const [scan, setScan] = useState<ScanResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [draft, setDraft] = useState<{ finding: Finding; draft: CraDraft } | null>(null)

  const load = useCallback(
    () => Promise.all([api.listComponents(asset.id), api.listFindings(asset.id)]),
    [asset.id],
  )
  const apply = useCallback(([c, f]: [Component[], Finding[]]) => {
    setComponents(c)
    setFindings(f)
  }, [])
  const fail = useCallback((err: unknown) => {
    setError(err instanceof Error ? err.message : 'Erro inesperado.')
  }, [])

  useEffect(() => {
    load().then(apply).catch(fail)
  }, [load, apply, fail])

  async function onFile(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return
    setError(null)
    setBusy(true)
    try {
      const sbom = JSON.parse(await file.text())
      const r = await api.importSbom(asset.id, sbom)
      setMessage(
        `SBOM carregada: ${r.total} componentes (${r.added} novos, ${r.updated} atualizados, ${r.removed} removidos).`,
      )
      apply(await load())
    } catch (err) {
      fail(err instanceof SyntaxError ? new Error('O ficheiro não é JSON válido.') : err)
    } finally {
      setBusy(false)
    }
  }

  async function runScan() {
    setError(null)
    setBusy(true)
    try {
      setScan(await api.scan(asset.id))
      apply(await load())
    } catch (err) {
      fail(err)
    } finally {
      setBusy(false)
    }
  }

  async function changeStatus(f: Finding, status: FindingStatus) {
    try {
      await api.setFindingStatus(f.id, status)
      apply(await load())
    } catch (err) {
      fail(err)
    }
  }

  async function openDraft(f: Finding) {
    try {
      setDraft({ finding: f, draft: await api.craDraft(f.id) })
    } catch (err) {
      fail(err)
    }
  }

  const exploited = findings.filter((f) => f.vulnerability.kev && f.status !== 'fixed' && f.status !== 'not_affected')

  return (
    <div>
      <button className="link back" onClick={onBack}>
        ← Voltar ao painel
      </button>
      <div className="detail-head">
        <h1>
          {asset.name} <span className="muted mono">{asset.version ?? ''}</span>
        </h1>
        <span className="muted">Módulo Produtos · Cyber Resilience Act</span>
      </div>

      {error && <div className="error">{error}</div>}

      {exploited.length > 0 && (
        <div className="banner-danger">
          <b>
            {exploited.length} vulnerabilidade{exploited.length > 1 ? 's' : ''} explorada
            {exploited.length > 1 ? 's' : ''} ativamente.
          </b>{' '}
          Confirma se afeta{exploited.length > 1 ? 'm' : ''} o produto. Se sim, o CRA exige um alerta inicial em 24 horas.
        </div>
      )}

      <section className="card toolbar">
        <div>
          <h2>1. Lista de componentes (SBOM)</h2>
          <p className="muted small">
            {components.length} componentes · {components.filter((c) => c.purl).length} com identificador para análise
          </p>
        </div>
        <label className="ghost file-btn">
          Carregar SBOM (CycloneDX JSON)
          <input type="file" accept=".json,application/json" onChange={onFile} disabled={busy} hidden />
        </label>
        <div>
          <h2>2. Vulnerabilidades</h2>
          <p className="muted small">OSV · FIRST EPSS · CISA KEV</p>
        </div>
        <button className="primary" onClick={runScan} disabled={busy || components.length === 0}>
          {busy ? 'A analisar…' : 'Procurar vulnerabilidades'}
        </button>
      </section>

      {message && <p className="muted small">{message}</p>}
      {scan && (
        <p className="muted small">
          Análise: {scan.components_checked} componentes verificados, {scan.vulnerabilities_found} vulnerabilidades,{' '}
          {scan.new_findings} novas, {scan.exploited} exploradas, {scan.alerts_created} alertas criados.
          {scan.warnings.map((w) => (
            <span key={w} className="warn-line">
              ⚠ {w}
            </span>
          ))}
        </p>
      )}

      <section className="card">
        <h2>3. Avaliação e notificação</h2>
        <table>
          <thead>
            <tr>
              <th>Gravidade</th>
              <th>Vulnerabilidade</th>
              <th>Componente</th>
              <th>Correção</th>
              <th>EPSS</th>
              <th>Estado</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {findings.length === 0 && (
              <tr>
                <td colSpan={7} className="muted">
                  Carrega a SBOM e carrega em «Procurar vulnerabilidades».
                </td>
              </tr>
            )}
            {findings.map((f) => (
              <tr key={f.id} className={f.status === 'fixed' || f.status === 'not_affected' ? 'dim' : ''}>
                <td>
                  <div className="stack">
                    <span className={`pill ${cvssClass(f.vulnerability.cvss_score)}`}>
                      CVSS {f.vulnerability.cvss_score?.toFixed(1) ?? '?'}
                    </span>
                    {f.vulnerability.kev && <span className="pill kev">Explorada</span>}
                  </div>
                </td>
                <td>
                  <b className="mono">{f.vulnerability.cve_id ?? f.vulnerability.source_id}</b>
                  <div className="muted small clamp">{f.vulnerability.summary}</div>
                </td>
                <td className="mono small">
                  {f.component.name}
                  <br />
                  {f.component.version}
                </td>
                <td className="mono small">{f.vulnerability.fixed_versions.join(', ') || '—'}</td>
                <td className="mono small">
                  {f.vulnerability.epss !== null ? `${(f.vulnerability.epss * 100).toFixed(1)}%` : '—'}
                </td>
                <td>
                  <select
                    value={f.status}
                    onChange={(e) => changeStatus(f, e.target.value as FindingStatus)}
                    aria-label="Estado da avaliação"
                  >
                    {Object.entries(STATUS_LABEL).map(([v, l]) => (
                      <option key={v} value={v}>
                        {l}
                      </option>
                    ))}
                  </select>
                  {f.aware_at && <div className="muted small">desde {fmt(f.aware_at)}</div>}
                </td>
                <td>
                  <button className="ghost small-btn" onClick={() => openDraft(f)}>
                    CRA
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      {draft && <DraftModal data={draft} onClose={() => setDraft(null)} />}
    </div>
  )
}

function DraftModal({ data, onClose }: { data: { finding: Finding; draft: CraDraft }; onClose: () => void }) {
  const { draft } = data
  const [copied, setCopied] = useState(false)

  async function copy() {
    try {
      await navigator.clipboard.writeText(draft.text)
      setCopied(true)
    } catch {
      setCopied(false)
    }
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="card modal" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
        <div className="modal-head">
          <h2>Notificação CRA — {data.finding.vulnerability.cve_id ?? data.finding.vulnerability.source_id}</h2>
          <button className="icon" onClick={onClose} aria-label="Fechar">
            ×
          </button>
        </div>
        <div className={draft.reportable ? 'banner-danger' : 'banner-info'}>{draft.reason}</div>
        <div className="deadlines">
          <div>
            <span className="muted small">Alerta inicial (24 h)</span>
            <b>{fmt(draft.deadlines.early_warning_due)}</b>
          </div>
          <div>
            <span className="muted small">Notificação (72 h)</span>
            <b>{fmt(draft.deadlines.notification_due)}</b>
          </div>
          <div>
            <span className="muted small">Relatório final (14 dias após correção)</span>
            <b>{fmt(draft.deadlines.final_report_due)}</b>
          </div>
        </div>
        <pre className="draft">{draft.text}</pre>
        <button className="primary" onClick={copy}>
          {copied ? 'Copiado ✓' : 'Copiar rascunho'}
        </button>
      </div>
    </div>
  )
}
