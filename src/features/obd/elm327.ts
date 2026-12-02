export type LiveReadings = {
  engineRpm: number | null
  coolantCelsius: number | null
  moduleVoltage: number | null
  milOn: boolean | null
  troubleCodeCount: number | null
  updatedAt: number
}

export type ElmCommand = (command: string, timeoutMs?: number) => Promise<string>

function responseBytes(response: string, marker: string, count: number): number[] | null {
  const normalized = response.replace(/SEARCHING\.\.\./gi, '').replace(/\s+/g, '').toUpperCase()
  const markerAt = normalized.indexOf(marker)
  if (markerAt < 0) return null

  const payload = normalized.slice(markerAt + marker.length)
  const bytes: number[] = []
  for (let offset = 0; offset + 2 <= payload.length && bytes.length < count; offset += 2) {
    const byte = Number.parseInt(payload.slice(offset, offset + 2), 16)
    if (!Number.isFinite(byte)) break
    bytes.push(byte)
  }
  return bytes.length === count ? bytes : null
}

export async function initializeElm327(command: ElmCommand): Promise<void> {
  const setup = ['ATZ', 'ATE0', 'ATL0', 'ATS0', 'ATH0', 'ATSP0']
  for (const [index, value] of setup.entries()) {
    await command(value, index === 0 ? 7000 : 4000)
  }
}

export async function readLiveReadings(command: ElmCommand): Promise<LiveReadings> {
  const safeCommand = async (value: string) => {
    try {
      return await command(value)
    } catch {
      return ''
    }
  }
  const rpmResponse = await safeCommand('010C')
  const coolantResponse = await safeCommand('0105')
  const voltageResponse = await safeCommand('0142')
  const statusResponse = await safeCommand('0101')

  const rpm = responseBytes(rpmResponse, '410C', 2)
  const coolant = responseBytes(coolantResponse, '4105', 1)
  const voltage = responseBytes(voltageResponse, '4142', 2)
  const status = responseBytes(statusResponse, '4101', 4)

  return {
    engineRpm: rpm ? ((rpm[0] * 256 + rpm[1]) / 4) : null,
    coolantCelsius: coolant ? coolant[0] - 40 : null,
    moduleVoltage: voltage ? (voltage[0] * 256 + voltage[1]) / 1000 : null,
    milOn: status ? (status[0] & 0x80) !== 0 : null,
    troubleCodeCount: status ? status[0] & 0x7f : null,
    updatedAt: Date.now(),
  }
}

export async function readTroubleCodes(command: ElmCommand): Promise<string[] | null> {
  const response = await command('03', 7000)
  const normalized = response.replace(/SEARCHING\.\.\./gi, '').replace(/\s+/g, '').toUpperCase()
  const markerAt = normalized.indexOf('43')
  if (markerAt < 0) return null

  const payload = normalized.slice(markerAt + 2)
  const codes: string[] = []
  const prefixes = ['P', 'C', 'B', 'U']
  for (let offset = 0; offset + 4 <= payload.length; offset += 4) {
    const pair = payload.slice(offset, offset + 4)
    if (pair === '0000') continue
    if (!/^[0-9A-F]{4}$/.test(pair)) break
    const first = Number.parseInt(pair.slice(0, 2), 16)
    const second = Number.parseInt(pair.slice(2), 16)
    const prefix = prefixes[first >> 6]
    const digit = (first >> 4) & 0x03
    codes.push(`${prefix}${digit}${(first & 0x0f).toString(16).toUpperCase()}${second.toString(16).padStart(2, '0').toUpperCase()}`)
  }
  return codes
}
