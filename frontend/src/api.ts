import { z } from 'zod'

export const prefix = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '') + '/api/v1'
export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message) }
}
export async function api<T>(path: string, method = 'GET', data?: unknown): Promise<T> {
  let response: Response
  try {
    response = await fetch(prefix + path, {
      method, credentials: 'include',
      signal: AbortSignal.timeout(65_000),
      headers: data === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: data === undefined ? undefined : JSON.stringify(data),
    })
  } catch (error) {
    const timedOut = error instanceof DOMException && error.name === 'TimeoutError'
    throw new ApiError(0, timedOut ? 'The service took too long to respond. Try again.' : 'Could not reach PRICE-PILOT. Check your connection and try again.')
  }
  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    const field = error.fields?.[0]
    const fallback = response.status >= 500 ? 'The service is temporarily unavailable. Try again shortly.' : 'The request could not be completed.'
    const detail = field?.message || (typeof error.detail === 'string' ? error.detail : fallback)
    throw new ApiError(response.status, detail)
  }
  if (response.status === 204) return undefined as T
  if (response.headers.get('content-type')?.includes('application/pdf')) return await response.blob() as T
  if (response.headers.get('content-type')?.includes('application/json')) return response.json()
  throw new ApiError(502, 'The service returned an unexpected response. Try again shortly.')
}

export const inr = (value: number) => new Intl.NumberFormat('en-IN', {
  style: 'currency', currency: 'INR', maximumFractionDigits: 0,
}).format(value)
export const number = (value: number) => new Intl.NumberFormat('en-IN', { maximumFractionDigits: 2 }).format(value)
export const date = (iso: string) => new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium' }).format(new Date(iso))
export const errorText = (error: unknown) => error instanceof Error ? error.message : 'The service is unavailable.'
export const isRetryable = (error: unknown) => error instanceof ApiError && (error.status === 0 || error.status >= 500)

export const vehicleSchema = z.object({
  model: z.string().trim().min(1, 'Choose a car model.'),
  vehicle_age: z.number().int().min(0).max(100),
  km_driven: z.number().int().min(0).max(10_000_000),
  mileage: z.number().positive().max(500),
  engine: z.number().positive().max(20_000),
  max_power: z.number().positive().max(3000),
  seats: z.number().int().min(1).max(50),
  seller_type: z.string().min(1),
  fuel_type: z.string().min(1),
  transmission_type: z.string().min(1),
})
export type Vehicle = z.infer<typeof vehicleSchema>
export const sample: Vehicle = {
  model: 'Creta', vehicle_age: 4, km_driven: 52000, mileage: 17.1, engine: 1497,
  max_power: 113.4, seats: 5, seller_type: 'Individual', fuel_type: 'Petrol', transmission_type: 'Automatic',
}
export type Options = {
  models: { value: string; label: string }[]; brands: string[]; fuel_type: string[];
  transmission_type: string[]; seller_type: string[]; seats: number[];
  bounds: Record<string, { min: number; max: number }>;
}
export type Point = { name: string; value: number; count?: number }
export type Status = { checksum?: string; state: 'available'|'not_configured'|'deferred'|'loading'|'error'; message?: string; version?: string; method?: 'age_mileage_scenario' }
export type User = { id: number; email: string; name: string; theme: Theme }
export type Theme = 'light'|'dark'|'system'
export type Deal = {
  difference: number; absolute_difference: number; percentage: number; verdict: string; tone: string;
  fair_threshold: number; high_threshold: number; negotiation: number[]; within_calibrated_interval?: boolean
}
export type Explanation = { method: string; baseline: number; factors: Point[] }
export type PriceInterval = { lower: number; upper: number; coverage: number; model_version: string }
export type Valuation = {
  id: number | null; vehicle: Vehicle; price: number; created_at: string; model_version: string;
  explanation: Explanation | null; asking_price: number | null; deal: Deal | null;
  interval: PriceInterval | null; intervals?: PriceInterval[];
}
export type CompareRow = { vehicle: Vehicle; price: number; ownership: OwnershipResult | null }
export type OwnershipResult = { total: number; annual: number; monthly: number; expenses: Record<string, number> }
export type OwnershipInput = {
  purchase_price: number; annual_km: number; mileage: number; fuel_cost: number; insurance: number;
  maintenance: number; registration: number; other_expenses: number; years: number; resale_value: number
}
export const ownershipDefaults: OwnershipInput = {
  purchase_price: 825000, annual_km: 15000, mileage: 17.1, fuel_cost: 105, insurance: 20000,
  maintenance: 12000, registration: 0, other_expenses: 0, years: 5, resale_value: 0,
}
export type Market = {
  source: string; version: string; last_updated: string | null; count: number; observations: number; average: number | null;
  brands: Point[]; age: Point[]; fuel: Point[]; transmission: Point[]; models: Point[]; sellers: Point[]; distance: Point[]; prices: Point[];
}
export type DashboardData = { predictions: number; saved: number; comparisons: number; deals: number; recent: Valuation[] }
export type CatalogueItem = { label: string; vehicle: Vehicle }
export const specLabels: Record<keyof Vehicle, string> = {
  model: 'Car model', vehicle_age: 'Vehicle age', km_driven: 'Kilometres driven',
  mileage: 'Mileage', engine: 'Engine capacity', max_power: 'Maximum power', seats: 'Seats',
  seller_type: 'Seller type', fuel_type: 'Fuel type', transmission_type: 'Transmission',
}
export function specValue(vehicle: Vehicle, key: keyof Vehicle) {
  const electric = vehicle.fuel_type === 'Electric'
  const gas = ['CNG', 'LPG'].includes(vehicle.fuel_type)
  const units: Partial<Record<keyof Vehicle, string>> = {vehicle_age:' yrs', km_driven:' km', engine: electric ? '' : ' cc', max_power:' bhp',
    mileage: electric ? '' : gas ? ' km/kg' : ' km/l' }
  const value = vehicle[key]
  return (typeof value === 'number' ? number(value) : value) + (units[key] || '')
}
