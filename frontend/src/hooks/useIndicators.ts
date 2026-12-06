import { useState, useEffect, useCallback, useRef } from 'react'
import { api } from '../services'
import { withRetry } from '../utils/retry'
import type { Indicator } from '../types'

export const PRED_TARGET_NAMES: Record<string, string> = { saturated_fat: '饱和脂肪' }

export function predictedIndicatorCode(target: string): string {
  return `${target}_pred`
}

export function predictedIndicatorName(target: string): string {
  return `${PRED_TARGET_NAMES[target] || target}（预测）`
}

type PredCfgMap = Record<string, Record<string, { enabled?: boolean }>>

function mergePredictedIndicators(base: Indicator[], predCfg: PredCfgMap): Indicator[] {
  const extra: Indicator[] = []
  const seen = new Set(base.map(i => i.code))
  for (const targets of Object.values(predCfg || {})) {
    for (const [target, cfg] of Object.entries(targets || {})) {
      if (!cfg?.enabled) continue
      const code = predictedIndicatorCode(target)
      if (seen.has(code)) continue
      seen.add(code)
      extra.push({ code, name: predictedIndicatorName(target) })
    }
  }
  return extra.length ? [...base, ...extra] : base
}

export function useIndicators() {
  const [indicators, setIndicators] = useState<Indicator[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const mountedRef = useRef(true)

  const fetch = useCallback(() => {
    setLoading(true)
    setError(null)
    withRetry(() => Promise.all([
      api.getIndicators(),
      api.getPredictionConfig().catch(() => ({} as PredCfgMap)),
    ]))
      .then(([res, predCfg]) => {
        if (mountedRef.current) setIndicators(mergePredictedIndicators(res.indicators || [], predCfg))
      })
      .catch(e => { if (mountedRef.current) setError(e.message) })
      .finally(() => { if (mountedRef.current) setLoading(false) })
  }, [])

  useEffect(() => {
    mountedRef.current = true
    fetch()
    return () => { mountedRef.current = false }
  }, [fetch])

  return { indicators, loading, error, refetch: fetch }
}
