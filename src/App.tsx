import { useEffect, useRef, useState } from 'react'
import { getSavedTheme, saveTheme, themeOptions, type Theme } from './features/appearance/theme'
import { initializeElm327, readLiveReadings, readTroubleCodes, type LiveReadings } from './features/obd/elm327'
import { connectWebObdAdapter, isWebBluetoothAvailable, type WebObdConnection } from './features/obd/webBluetooth'
import './App.css'
import './themes.css'

type Section = 'overview' | 'diagnostics' | 'history' | 'appearance'
const navItems: { id: Section; label: string; icon: string }[] = [
  { id: 'overview', label: 'Overview', icon: '◫' },
  { id: 'diagnostics', label: 'Diagnostics', icon: '⌁' },
  { id: 'history', label: 'Scan history', icon: '↻' },
  { id: 'appearance', label: 'Appearance', icon: '◐' },
]

function App() {
  const [section, setSection] = useState<Section>('overview')
  const [theme, setTheme] = useState<Theme>(() => getSavedTheme())
  const [online, setOnline] = useState(navigator.onLine)
  const [installPrompt, setInstallPrompt] = useState<BeforeInstallPromptEvent | null>(null)
  const [bluetoothAvailable, setBluetoothAvailable] = useState(isWebBluetoothAvailable)
  const [connection, setConnection] = useState<WebObdConnection | null>(null)
  const [connecting, setConnecting] = useState(false)
  const [connectionError, setConnectionError] = useState('')
  const [readings, setReadings] = useState<LiveReadings | null>(null)
  const [codes, setCodes] = useState<string[] | null>(null)
  const [readingCodes, setReadingCodes] = useState(false)
  const [codesError, setCodesError] = useState('')
  const connectionRef = useRef<WebObdConnection | null>(null)

  useEffect(() => {
    const updateOnline = () => setOnline(navigator.onLine)
    const captureInstallPrompt = (event: Event) => {
      event.preventDefault()
      setInstallPrompt(event as BeforeInstallPromptEvent)
    }
    const updateBluetoothAvailability = () => setBluetoothAvailable(isWebBluetoothAvailable())
    window.addEventListener('online', updateOnline)
    window.addEventListener('offline', updateOnline)
    window.addEventListener('beforeinstallprompt', captureInstallPrompt)
    window.addEventListener('pageshow', updateBluetoothAvailability)
    return () => {
      window.removeEventListener('online', updateOnline)
      window.removeEventListener('offline', updateOnline)
      window.removeEventListener('beforeinstallprompt', captureInstallPrompt)
      window.removeEventListener('pageshow', updateBluetoothAvailability)
    }
  }, [])

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    document.documentElement.style.colorScheme = theme.startsWith('light') ? 'light' : 'dark'
    saveTheme(theme)
  }, [theme])

  useEffect(() => {
    if (!connection) return
    let cancelled = false
    let timer = 0
    const poll = async () => {
      const next = await readLiveReadings(connection.command)
      if (cancelled) return
      setReadings(next)
      timer = window.setTimeout(() => void poll(), 5000)
    }
    void poll()
    return () => {
      cancelled = true
      window.clearTimeout(timer)
    }
  }, [connection])

  useEffect(() => () => connectionRef.current?.disconnect(), [])

  const installApp = async () => {
    if (!installPrompt) return
    await installPrompt.prompt()
    setInstallPrompt(null)
  }

  const disconnectAdapter = () => {
    connectionRef.current?.disconnect()
    connectionRef.current = null
    setConnection(null)
    setReadings(null)
    setCodes(null)
    setConnectionError('')
  }

  const handleDisconnect = () => {
    connectionRef.current = null
    setConnection(null)
    setReadings(null)
    setCodes(null)
    setConnectionError('The adapter disconnected.')
  }

  const connectAdapter = async () => {
    if (!bluetoothAvailable) {
      setConnectionError('Web Bluetooth needs HTTPS and a supported Chromium browser. Bluetooth Classic SPP adapters are not supported in this web preview.')
      return
    }
    setConnecting(true)
    setConnectionError('')
    setReadings(null)
    try {
      const adapter = await connectWebObdAdapter(handleDisconnect)
      connectionRef.current = adapter
      try {
        await initializeElm327(adapter.command)
      } catch (error) {
        adapter.disconnect()
        connectionRef.current = null
        throw error
      }
      setConnection(adapter)
    } catch (error) {
      const message = error instanceof Error ? error.message : 'The OBD-II adapter could not be connected.'
      if (!message.toLowerCase().includes('cancel')) setConnectionError(message)
    } finally {
      setConnecting(false)
    }
  }

  const scanTroubleCodes = async () => {
    if (!connection) return
    setReadingCodes(true)
    setCodesError('')
    setCodes(null)
    try {
      const result = await readTroubleCodes(connection.command)
      if (result === null) setCodesError('The ECU did not return Mode 03 diagnostic data.')
      else setCodes(result)
    } catch (error) {
      setCodesError(error instanceof Error ? error.message : 'Could not read diagnostic trouble codes.')
    } finally {
      setReadingCodes(false)
    }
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
          <div className="nav-caption">WORKSPACE</div>
          {navItems.map((item) => <button className={`nav-item ${section === item.id ? 'active' : ''}`} key={item.id} onClick={() => setSection(item.id)} type="button"><span className="nav-icon" aria-hidden="true">{item.icon}</span><span>{item.label}</span>{item.id === 'history' && <span className="nav-count">0</span>}</button>)}
        </nav>
        <div className="sidebar-bottom"><div className="offline-note"><span className={`status-dot ${online ? 'online' : ''}`} /><span>{online ? 'Ready to work offline' : 'Offline mode'}</span></div><div className="sidebar-footer"><span className="version-dot" />MotoScan Preview <span>v0.2</span></div></div>
      </aside>

      <main className="main-area">
        <header className="topbar"><div className="breadcrumbs"><span>My garage</span><span className="crumb-separator">/</span><strong>{navItems.find((item) => item.id === section)?.label}</strong></div><div className="topbar-actions"><span className="platform-badge"><span className="platform-dot" />PWA PREVIEW</span>{installPrompt && <button className="install-button" onClick={installApp} type="button">Install app</button>}<span className="avatar-button" aria-label="MotoScan local workspace">M</span></div></header>
        <div className="content-wrap">
          {section === 'overview' && <Overview
            bluetoothAvailable={bluetoothAvailable}
            connection={connection}
            connecting={connecting}
            connectionError={connectionError}
            readings={readings}
            onConnect={() => void connectAdapter()}
            onDisconnect={disconnectAdapter}
            onOpenHistory={() => setSection('history')}
          />}
          {section === 'diagnostics' && <Diagnostics
            connected={Boolean(connection)}
            codes={codes}
            error={codesError}
            reading={readingCodes}
            onScan={() => void scanTroubleCodes()}
          />}
          {section === 'history' && <History />}
          {section === 'appearance' && <Appearance theme={theme} onChange={setTheme} />}
        </div>
      </main>
    </div>
  )
}

function Overview({ bluetoothAvailable, connection, connecting, connectionError, readings, onConnect, onDisconnect, onOpenHistory }: {
  bluetoothAvailable: boolean
  connection: WebObdConnection | null
  connecting: boolean
  connectionError: string
  readings: LiveReadings | null
  onConnect: () => void
  onDisconnect: () => void
  onOpenHistory: () => void
}) {
  const engineStatus = readings?.milOn === null || readings === null ? '—' : readings.milOn ? 'MIL on' : 'No MIL'
  return <>
    <PageHeading title="Overview" subtitle="A clear picture of your vehicle starts with a connection." />
    <section className="connection-card" aria-labelledby="connection-title">
      <div className="connection-grid" aria-hidden="true">{Array.from({ length: 9 }, (_, index) => <span key={index} />)}</div>
      <div className="connection-content">
        <div className={`connection-status ${connection ? 'connected' : ''}`}><span className="pulse-dot" />{connection ? `CONNECTED · ${connection.deviceName}` : connecting ? 'CONNECTING' : 'NOT CONNECTED'}</div>
        <h2 id="connection-title">{connection ? 'Live link to your vehicle.' : 'Your garage is ready.'}</h2>
        <p>{connection ? 'Readings below come from the connected adapter and vehicle ECU.' : 'Connect a BLE OBD-II adapter to request real vehicle data from your ECU.'}</p>
        <button className="connect-button" type="button" onClick={connection ? onDisconnect : onConnect} disabled={connecting || (!bluetoothAvailable && !connection)}>
          <span className="bluetooth-icon">ᛒ</span>{connecting ? 'Connecting…' : connection ? 'Disconnect adapter' : 'Connect an adapter'}<span className="button-arrow">{connection ? '×' : '→'}</span>
        </button>
        <div className="browser-note"><span>ⓘ</span>{connectionError || (bluetoothAvailable ? 'BLE adapters with a supported ELM327 serial profile are required.' : 'Use HTTPS in Chrome or Edge. Bluetooth Classic SPP is not available through this web preview.')}</div>
      </div>
      <div className="connection-art" aria-hidden="true"><div className="orbit orbit-one" /><div className="orbit orbit-two" /><div className="sensor-ring"><div className="sensor-core"><span className="sensor-wave">⌁</span></div></div><span className="signal signal-a" /><span className="signal signal-b" /><span className="signal signal-c" /><div className="sensor-label">OBD<span>II</span></div></div>
    </section>

    <div className="section-title-row"><div><h2>Vehicle health</h2><p>{connection ? 'Values reported by the ECU; unsupported PIDs remain unavailable.' : 'Live readings will appear when an adapter is connected.'}</p></div><span className="unavailable-pill">{connection ? 'LIVE ECU DATA' : 'AWAITING CONNECTION'}</span></div>
    <section className="metric-grid" aria-label="Vehicle readings">
      <MetricCard icon="⌁" label="Engine status" value={engineStatus} unit="" detail={readings?.milOn === null || readings === null ? (connection ? 'PID not reported' : 'No vehicle connected') : `${readings.troubleCodeCount ?? '—'} stored codes`} tone="blue" />
      <MetricCard icon="◉" label="ECU voltage" value={readings?.moduleVoltage == null ? '—' : readings.moduleVoltage.toFixed(1)} unit={readings?.moduleVoltage == null ? '' : 'V'} detail={readings?.moduleVoltage == null ? (connection ? 'PID not reported' : 'No reading available') : 'Read from PID 0142'} tone="amber" />
      <MetricCard icon="⌾" label="Coolant temperature" value={readings?.coolantCelsius == null ? '—' : String(readings.coolantCelsius)} unit={readings?.coolantCelsius == null ? '' : '°C'} detail={readings?.coolantCelsius == null ? (connection ? 'PID not reported' : 'No reading available') : 'Read from PID 0105'} tone="coral" />
      <MetricCard icon="⏱" label="Engine speed" value={readings?.engineRpm == null ? '—' : String(Math.round(readings.engineRpm))} unit={readings?.engineRpm == null ? '' : 'RPM'} detail={readings?.engineRpm == null ? (connection ? 'PID not reported' : 'No reading available') : 'Read from PID 010C'} tone="violet" />
    </section>

    <div className="bottom-grid"><section className="panel scan-panel"><div className="panel-heading"><div><div className="panel-kicker">DIAGNOSTIC SUMMARY</div><h2>Trouble codes</h2></div><span className="count-badge">{readings?.troubleCodeCount ?? '—'}</span></div><div className="empty-state"><span className="empty-icon">⌁</span><div><strong>{connection ? 'Scan from Diagnostics' : 'No scan data yet'}</strong><p>{connection ? 'Read active diagnostic trouble codes from the ECU.' : 'Connect an adapter before requesting diagnostic data.'}</p></div></div></section><section className="panel session-panel"><div className="panel-heading"><div><div className="panel-kicker">RECENT ACTIVITY</div><h2>Latest scan</h2></div><button className="text-button" type="button" onClick={onOpenHistory}>View history <span>→</span></button></div><div className="latest-empty"><div className="scan-glyph">⌕</div><div><strong>No scans saved</strong><p>Scan history stays empty until a scan is explicitly saved.</p></div></div><div className="local-storage-note"><span className="lock-icon">▣</span> Your vehicle data stays on this device.</div></section></div>
    <footer className="main-footer"><span>Adapter connection is available in supported Chromium browsers over HTTPS.</span><span>Offline-first <i /> Private by design</span></footer>
  </>
}

function Diagnostics({ connected, codes, error, reading, onScan }: { connected: boolean; codes: string[] | null; error: string; reading: boolean; onScan: () => void }) {
  return <>
    <PageHeading title="Diagnostics" subtitle="Read trouble codes reported by the connected ECU." />
    <section className="panel diagnostics-page">
      <div className="panel-heading"><div><div className="panel-kicker">MODE 03</div><h2>Diagnostic trouble codes</h2></div><button className="action-button" type="button" disabled={!connected || reading} onClick={onScan}>{reading ? 'Reading…' : 'Read codes'}</button></div>
      {!connected && <EmptyMessage title="No adapter connected" detail="Connect a supported BLE OBD-II adapter from Overview before requesting codes." />}
      {error && <p className="inline-error" role="alert">{error}</p>}
      {codes && (codes.length === 0 ? <EmptyMessage title="No trouble codes reported" detail="The ECU returned a valid Mode 03 response with no stored codes." /> : <ul className="code-list">{codes.map((code) => <li key={code}><code>{code}</code><span>Reported by the ECU</span></li>)}</ul>)}
    </section>
    <p className="safety-note">MotoScan reads diagnostic data only. It does not clear codes or change vehicle settings.</p>
  </>
}

function History() {
  return <>
    <PageHeading title="Scan history" subtitle="Scan sessions are stored only when you choose to save them." />
    <section className="panel section-empty-page"><span className="empty-icon">↻</span><div><strong>No scan sessions saved</strong><p>Connect to a vehicle, read diagnostic data, and explicitly save a session to see it here.</p></div></section>
  </>
}

function Appearance({ theme, onChange }: { theme: Theme; onChange: (theme: Theme) => void }) {
  return <>
    <PageHeading title="Appearance" subtitle="Choose how MotoScan looks on this device." />
    <section className="appearance-section" aria-labelledby="theme-title">
      <div className="appearance-heading"><div><div className="panel-kicker">DISPLAY</div><h2 id="theme-title">Theme</h2><p>Your selection is saved locally and works offline.</p></div></div>
      <div className="theme-grid" role="radiogroup" aria-label="Color theme">
        {themeOptions.map((option) => <button key={option.id} type="button" role="radio" aria-checked={theme === option.id} className={`theme-option theme-${option.id} ${theme === option.id ? 'selected' : ''}`} onClick={() => onChange(option.id)}>
          <span className="theme-preview" aria-hidden="true"><i /><i /><i /><b /></span><span className="theme-option-copy"><strong>{option.label}</strong><small>{option.description}</small></span><span className="theme-check" aria-hidden="true">{theme === option.id ? '✓' : ''}</span>
        </button>)}
      </div>
    </section>
    <section className="panel bluetooth-info"><span className="bluetooth-info-icon">ᛒ</span><div><strong>Bluetooth adapter support</strong><p>This PWA can connect to BLE adapters that expose an ELM327 serial service in Chrome or Edge over HTTPS. Bluetooth Classic SPP adapters require a native Android app.</p></div></section>
  </>
}

function PageHeading({ title, subtitle }: { title: string; subtitle: string }) {
  return <div className="page-heading"><div><div className="eyebrow">MOTOSCAN WORKSPACE</div><h1>{title}</h1><p className="page-subtitle">{subtitle}</p></div><div className="date-chip"><span className="calendar-icon">▦</span>{new Intl.DateTimeFormat(undefined, { weekday: 'short', month: 'short', day: 'numeric' }).format(new Date())}</div></div>
}

function MetricCard({ icon, label, value, unit, detail, tone }: { icon: string; label: string; value: string; unit: string; detail: string; tone: string }) {
  return <article className="metric-card"><div className="metric-top"><span className={`metric-icon ${tone}`}>{icon}</span><span className="unavailable-mark">{value === '—' ? '—' : 'LIVE'}</span></div><div className="metric-label">{label}</div><div className="metric-value">{value}<span>{unit}</span></div><div className="metric-detail"><span className="detail-dot" />{detail}</div></article>
}

function EmptyMessage({ title, detail }: { title: string; detail: string }) {
  return <div className="empty-state"><span className="empty-icon">⌁</span><div><strong>{title}</strong><p>{detail}</p></div></div>
}

interface BeforeInstallPromptEvent extends Event { prompt: () => Promise<void> }
export default App
