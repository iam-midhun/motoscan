import { useEffect, useState } from 'react'
import './App.css'

type Section = 'overview' | 'diagnostics' | 'history'
const navItems: { id: Section; label: string; icon: string }[] = [
  { id: 'overview', label: 'Overview', icon: '◫' },
  { id: 'diagnostics', label: 'Diagnostics', icon: '⌁' },
  { id: 'history', label: 'Scan history', icon: '↻' },
]

function App() {
  const [section, setSection] = useState<Section>('overview')
  const [online, setOnline] = useState(navigator.onLine)
  const [installPrompt, setInstallPrompt] = useState<BeforeInstallPromptEvent | null>(null)

  useEffect(() => {
    const updateOnline = () => setOnline(navigator.onLine)
    const captureInstallPrompt = (event: Event) => {
      event.preventDefault()
      setInstallPrompt(event as BeforeInstallPromptEvent)
    }
    window.addEventListener('online', updateOnline)
    window.addEventListener('offline', updateOnline)
    window.addEventListener('beforeinstallprompt', captureInstallPrompt)
    return () => {
      window.removeEventListener('online', updateOnline)
      window.removeEventListener('offline', updateOnline)
      window.removeEventListener('beforeinstallprompt', captureInstallPrompt)
    }
  }, [])

  const installApp = async () => {
    if (!installPrompt) return
    await installPrompt.prompt()
    setInstallPrompt(null)
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#overview" onClick={() => setSection('overview')} aria-label="MotoScan home">
          <span className="brand-mark"><span /></span><span className="brand-name">moto<span>scan</span></span>
        </a>
        <div className="garage-label">WORKSPACE</div>
        <div className="garage-switcher"><span className="garage-avatar">G</span><span className="garage-copy"><strong>My garage</strong><small>Personal workspace</small></span><span className="chevron">⌄</span></div>
        <nav className="primary-nav" aria-label="Main navigation">
          <div className="nav-caption">DIAGNOSTICS</div>
          {navItems.map((item) => <button className={`nav-item ${section === item.id ? 'active' : ''}`} key={item.id} onClick={() => setSection(item.id)} type="button"><span className="nav-icon" aria-hidden="true">{item.icon}</span><span>{item.label}</span>{item.id === 'history' && <span className="nav-count">0</span>}</button>)}
        </nav>
        <div className="sidebar-bottom"><div className="offline-note"><span className={`status-dot ${online ? 'online' : ''}`} /><span>{online ? 'Ready to work offline' : 'Offline mode'}</span></div><div className="sidebar-footer"><span className="version-dot" />MotoScan Preview <span>v0.1</span></div></div>
      </aside>

      <main className="main-area">
        <header className="topbar"><div className="breadcrumbs"><span>My garage</span><span className="crumb-separator">/</span><strong>{navItems.find((item) => item.id === section)?.label}</strong></div><div className="topbar-actions"><span className="platform-badge"><span className="platform-dot" />WEB PREVIEW</span>{installPrompt && <button className="install-button" onClick={installApp} type="button">Install app</button>}<button className="avatar-button" aria-label="Account menu" type="button">M</button></div></header>
        <div className="content-wrap">
          {section === 'overview' ? (
            <>
          <div className="page-heading"><div><div className="eyebrow">YOUR VEHICLE, AT A GLANCE</div><h1>{section === 'overview' ? 'Overview' : section === 'diagnostics' ? 'Diagnostics' : 'Scan history'}</h1><p className="page-subtitle">A clear picture of your vehicle starts with a connection.</p></div><div className="date-chip"><span className="calendar-icon">▦</span>{new Intl.DateTimeFormat(undefined, { weekday: 'short', month: 'short', day: 'numeric' }).format(new Date())}</div></div>

          <section className="connection-card" aria-labelledby="connection-title"><div className="connection-grid" aria-hidden="true"><span /><span /><span /><span /><span /><span /><span /><span /><span /></div><div className="connection-content"><div className="connection-status"><span className="pulse-dot" />NOT CONNECTED</div><h2 id="connection-title">Your garage is ready.</h2><p>Connect an OBD-II adapter to see live vehicle data and run a diagnostic scan.</p><button className="connect-button" type="button" disabled title="Bluetooth support is planned for the Android app"><span className="bluetooth-icon">ᛒ</span>Connect an adapter<span className="button-arrow">→</span></button><div className="browser-note"><span>ⓘ</span> Adapter connectivity is not available in this web preview.</div></div><div className="connection-art" aria-hidden="true"><div className="orbit orbit-one" /><div className="orbit orbit-two" /><div className="sensor-ring"><div className="sensor-core"><span className="sensor-wave">⌁</span></div></div><span className="signal signal-a" /><span className="signal signal-b" /><span className="signal signal-c" /><div className="sensor-label">OBD<span>II</span></div></div></section>

          <div className="section-title-row"><div><h2>Vehicle health</h2><p>Live readings will appear when an adapter is connected.</p></div><span className="unavailable-pill">AWAITING CONNECTION</span></div>
          <section className="metric-grid" aria-label="Vehicle readings"><MetricCard icon="⌁" label="Engine status" value="—" unit="" detail="No vehicle connected" tone="blue" /><MetricCard icon="◉" label="Battery voltage" value="—" unit="V" detail="No reading available" tone="amber" /><MetricCard icon="⌾" label="Engine temperature" value="—" unit="°C" detail="No reading available" tone="coral" /><MetricCard icon="⏱" label="Engine speed" value="—" unit="RPM" detail="No reading available" tone="violet" /></section>

          <div className="bottom-grid"><section className="panel scan-panel"><div className="panel-heading"><div><div className="panel-kicker">DIAGNOSTIC SUMMARY</div><h2>Trouble codes</h2></div><span className="count-badge">0</span></div><div className="empty-state"><span className="empty-icon">✓</span><div><strong>No scan data yet</strong><p>Connect an adapter to read diagnostic trouble codes from your vehicle.</p></div></div></section><section className="panel session-panel"><div className="panel-heading"><div><div className="panel-kicker">RECENT ACTIVITY</div><h2>Latest scan</h2></div><button className="text-button" type="button" onClick={() => setSection('history')}>View history <span>→</span></button></div><div className="latest-empty"><div className="scan-glyph">⌕</div><div><strong>No scans saved</strong><p>Your scan sessions will be stored on this device.</p></div></div><div className="local-storage-note"><span className="lock-icon">▣</span> Your vehicle data stays on this device.</div></section></div>
          <footer className="main-footer"><span>Made for the moments before the warning light becomes a worry.</span><span>Offline-first <i /> Private by design</span></footer>
            </>
          ) : (
            <>
              <div className="page-heading"><div><div className="eyebrow">YOUR VEHICLE, AT A GLANCE</div><h1>{section === 'diagnostics' ? 'Diagnostics' : 'Scan history'}</h1><p className="page-subtitle">{section === 'diagnostics' ? 'Diagnostic scans will be available when an OBD-II adapter is supported.' : 'Saved scan sessions will appear here when diagnostics are available.'}</p></div><div className="date-chip"><span className="calendar-icon">▦</span>{new Intl.DateTimeFormat(undefined, { weekday: 'short', month: 'short', day: 'numeric' }).format(new Date())}</div></div>
              <section className="panel section-empty-page"><span className="empty-icon">{section === 'diagnostics' ? '⌁' : '↻'}</span><div><strong>{section === 'diagnostics' ? 'Adapter connection unavailable' : 'No scan sessions saved'}</strong><p>{section === 'diagnostics' ? 'This web preview cannot connect to a vehicle. No diagnostic readings or trouble codes are being shown.' : 'MotoScan has no saved sessions on this device yet. Real scan sessions will be stored locally when adapter support is implemented.'}</p></div></section>
              <footer className="main-footer"><span>Vehicle connection is not available in this web preview.</span><span>Offline-first <i /> Private by design</span></footer>
            </>
          )}
        </div>
      </main>
    </div>
  )
}

function MetricCard({ icon, label, value, unit, detail, tone }: { icon: string; label: string; value: string; unit: string; detail: string; tone: string }) {
  return <article className="metric-card"><div className="metric-top"><span className={`metric-icon ${tone}`}>{icon}</span><span className="unavailable-mark">—</span></div><div className="metric-label">{label}</div><div className="metric-value">{value}<span>{unit}</span></div><div className="metric-detail"><span className="detail-dot" />{detail}</div></article>
}

interface BeforeInstallPromptEvent extends Event { prompt: () => Promise<void> }
export default App
