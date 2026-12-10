import { describe, expect, it } from 'vitest'
import { inr, sample, specValue, vehicleSchema } from '../src/api'

describe('vehicle presentation', () => {
  it('uses Indian digit grouping for values', () => {
    expect(inr(1234567)).toBe('₹12,34,567')
  })
  it('validates numbers and known required inputs', () => {
    expect(vehicleSchema.safeParse(sample).success).toBe(true)
    expect(vehicleSchema.safeParse({...sample, km_driven:-20}).success).toBe(false)
    expect(vehicleSchema.safeParse({...sample, mileage:''}).success).toBe(false)
    expect(vehicleSchema.safeParse({...sample, model:''}).success).toBe(false)
  })
  it('labels fuel mileage appropriately', () => {
    expect(specValue(sample, 'mileage')).toBe('17.1 km/l')
    expect(specValue({...sample, fuel_type:'CNG'}, 'mileage')).toBe('17.1 km/kg')
    expect(specValue({...sample, fuel_type:'Electric'}, 'mileage')).toBe('17.1')
  })
})
