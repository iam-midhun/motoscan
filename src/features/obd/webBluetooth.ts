import type { ElmCommand } from './elm327'

const BLE_SERVICE_UUIDS = [
  'ffe0',
  'fff0',
  '6e400001-b5a3-f393-e0a9-e50e24dcca9e',
]

type CharacteristicProperties = {
  write: boolean
  writeWithoutResponse: boolean
  notify: boolean
  indicate: boolean
}

type BleCharacteristic = EventTarget & {
  value: DataView | null
  properties: CharacteristicProperties
  startNotifications(): Promise<BleCharacteristic>
  writeValueWithResponse?(value: ArrayBuffer): Promise<void>
  writeValueWithoutResponse?(value: ArrayBuffer): Promise<void>
}

type BleService = {
  getCharacteristics(): Promise<BleCharacteristic[]>
}

type BleServer = {
  connected: boolean
  connect(): Promise<BleServer>
  getPrimaryService(uuid: string): Promise<BleService>
  disconnect(): void
}

type BleDevice = EventTarget & {
  id: string
  name?: string
  gatt?: BleServer
}

type BluetoothApi = {
  requestDevice(options: { acceptAllDevices: true; optionalServices: string[] }): Promise<BleDevice>
}

type NavigatorWithBluetooth = Navigator & { bluetooth?: BluetoothApi }

export type WebObdConnection = {
  deviceName: string
  command: ElmCommand
  disconnect(): void
}

class ElmBleChannel {
  private pending: { resolve: (response: string) => void; reject: (error: Error) => void; timer: number } | null = null
  private buffer = ''
  private queue: Promise<void> = Promise.resolve()
  private readonly write: (value: ArrayBuffer) => Promise<void>

  constructor(write: (value: ArrayBuffer) => Promise<void>) {
    this.write = write
  }

  readonly command: ElmCommand = (command, timeoutMs = 4000) => {
    const result = this.queue.then(() => this.sendCommand(command, timeoutMs))
    this.queue = result.then(() => undefined, () => undefined)
    return result
  }

  private async sendCommand(command: string, timeoutMs: number): Promise<string> {
    if (this.pending) throw new Error('The adapter is still responding to the previous command.')

    let timer = 0
    const response = new Promise<string>((resolve, reject) => {
      timer = window.setTimeout(() => {
        this.pending = null
        reject(new Error(`No response received for ${command}. Check the adapter and ignition.`))
      }, timeoutMs)
      this.pending = { resolve, reject, timer }
    })

    try {
      const bytes = new TextEncoder().encode(`${command}\r`)
      await this.write(bytes.buffer as ArrayBuffer)
      return await response
    } catch (error) {
      window.clearTimeout(timer)
      this.pending = null
      throw error
    }
  }

  receive(value: DataView | null): void {
    if (!value || !this.pending) return
    this.buffer += new TextDecoder().decode(value)
    const promptAt = this.buffer.indexOf('>')
    if (promptAt < 0) return

    const response = this.buffer.slice(0, promptAt)
    this.buffer = this.buffer.slice(promptAt + 1)
    const pending = this.pending
    this.pending = null
    window.clearTimeout(pending.timer)
    pending.resolve(response)
  }
}

function isWritable(characteristic: BleCharacteristic): boolean {
  return characteristic.properties.write || characteristic.properties.writeWithoutResponse
}

export function isWebBluetoothAvailable(): boolean {
  return typeof window !== 'undefined'
    && window.isSecureContext
    && typeof (navigator as NavigatorWithBluetooth).bluetooth?.requestDevice === 'function'
}

export async function connectWebObdAdapter(onDisconnected: () => void): Promise<WebObdConnection> {
  const bluetooth = (navigator as NavigatorWithBluetooth).bluetooth
  if (!bluetooth || !isWebBluetoothAvailable()) {
    throw new Error('Web Bluetooth is unavailable. Open MotoScan over HTTPS in a supported Chromium browser.')
  }

  const device = await bluetooth.requestDevice({ acceptAllDevices: true, optionalServices: BLE_SERVICE_UUIDS })
  if (!device.gatt) throw new Error('This Bluetooth device does not expose a BLE GATT server.')

  device.addEventListener('gattserverdisconnected', onDisconnected)
  const server = await device.gatt.connect()
  let selected: { characteristics: BleCharacteristic[] } | null = null
  for (const uuid of BLE_SERVICE_UUIDS) {
    try {
      const service = await server.getPrimaryService(uuid)
      const characteristics = await service.getCharacteristics()
      selected = { characteristics }
      break
    } catch {
      // Try the next common BLE serial profile exposed by this adapter.
    }
  }

  if (!selected) {
    server.disconnect()
    throw new Error('The adapter did not expose a supported BLE serial service (FFE0, FFF0, or Nordic UART).')
  }

  const receive = selected.characteristics.find((characteristic) => characteristic.properties.notify || characteristic.properties.indicate)
  const transmit = selected.characteristics.find(isWritable)
  if (!receive || !transmit) {
    server.disconnect()
    throw new Error('The BLE service needs a writable characteristic and a notification characteristic to exchange ELM327 data.')
  }

  const channel = new ElmBleChannel(async (value) => {
    if (transmit.properties.write && transmit.writeValueWithResponse) {
      await transmit.writeValueWithResponse(value)
    } else if (transmit.writeValueWithoutResponse) {
      await transmit.writeValueWithoutResponse(value)
    } else {
      throw new Error('The adapter’s BLE write characteristic is not supported by this browser.')
    }
  })

  receive.addEventListener('characteristicvaluechanged', (event) => {
    const characteristic = event.currentTarget as BleCharacteristic | null
    channel.receive(characteristic?.value ?? null)
  })
  await receive.startNotifications()

  return {
    deviceName: device.name?.trim() || 'OBD-II BLE adapter',
    command: channel.command,
    disconnect: () => {
      device.removeEventListener('gattserverdisconnected', onDisconnected)
      if (server.connected) server.disconnect()
    },
  }
}
