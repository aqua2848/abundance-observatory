export type ScoreInput = { value: number | null; weight: number; normalized: boolean }

export function weightedScore(inputs: ScoreInput[], minimumCoverage: number): { score: number | null; coverage: number; reason?: string } {
  const eligible = inputs.filter((item) => item.normalized)
  const available = eligible.filter((item) => item.value !== null && Number.isFinite(item.value))
  const denominator = eligible.reduce((sum, item) => sum + item.weight, 0)
  const coverage = denominator === 0 ? 0 : available.reduce((sum, item) => sum + item.weight, 0) / denominator

  if (denominator === 0) return { score: null, coverage: 0, reason: '正規化根拠のある指標がありません' }
  if (coverage < minimumCoverage) return { score: null, coverage, reason: 'データカバレッジが最低基準を下回っています' }

  const weight = available.reduce((sum, item) => sum + item.weight, 0)
  const score = available.reduce((sum, item) => sum + (item.value as number) * item.weight, 0) / weight
  return { score, coverage }
}

export function geometricAti(scores: [number | null, number | null, number | null]): number | null {
  if (scores.some((score) => score === null || !Number.isFinite(score) || score < 0 || score > 100)) return null
  const [technical, economic, social] = scores as [number, number, number]
  if (scores.includes(0)) return 0
  return Math.cbrt(technical * economic * social)
}
