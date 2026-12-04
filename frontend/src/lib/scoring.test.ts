import { describe, expect, it } from 'vitest'
import { geometricAti, weightedScore } from './scoring'

describe('weightedScore', () => {
  it('does not treat missing observations as zero', () => {
    const result = weightedScore([
      { value: 70, weight: 1, normalized: true },
      { value: null, weight: 1, normalized: true },
    ], 0.75)
    expect(result.score).toBeNull()
    expect(result.coverage).toBe(0.5)
  })

  it('ignores indicators without a defensible normalization', () => {
    expect(weightedScore([{ value: 99, weight: 1, normalized: false }], 0).score).toBeNull()
  })

  it('calculates a weighted score when coverage is sufficient', () => {
    expect(weightedScore([
      { value: 40, weight: 1, normalized: true },
      { value: 80, weight: 3, normalized: true },
    ], 1).score).toBe(70)
  })
})

describe('geometricAti', () => {
  it('returns no index while any abundance axis is unavailable', () => {
    expect(geometricAti([60, 40, null])).toBeNull()
  })

  it('uses the geometric mean and preserves zero', () => {
    expect(geometricAti([8, 27, 64])).toBeCloseTo(24)
    expect(geometricAti([0, 50, 50])).toBe(0)
  })
})
