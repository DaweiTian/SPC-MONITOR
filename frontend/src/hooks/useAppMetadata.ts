import { useState, useEffect, useCallback, useRef } from 'react'
import { api } from '../services/api'
import { withRetry } from '../utils/retry'
import { PRED_TARGET_NAMES } from './useIndicators'

export function useAppMetadata() {
  const [aliases, setAliases] = useState<{ products: Record<string, string>; indicators: Record<string, string> }>({ products: {}, indicators: {} })
  const [productStatus, setProductStatus] = useState<Record<string, string>>({})
  const [specLimits, setSpecLimits] = useState<Record<string, Record<string, { lsl?: number; usl?: number; target?: number }>>>({})
  const [loading, setLoading] = useState(true)
  const mountedRef = useRef(true)

  useEffect(() => {
    mountedRef.current = true
    withRetry(() => Promise.all([
      api.getAliases(),
      api.getProductStatus(),
      api.getSpecLimits(),
    ])).then(([aliasData, statusData, limitsData]) => {
      if (!mountedRef.current) return
      setAliases(aliasData)
      setProductStatus(statusData)
      setSpecLimits(limitsData)
    }).catch(console.error)
      .finally(() => { if (mountedRef.current) setLoading(false) })
    return () => { mountedRef.current = false }
  }, [])

  const getIndicatorName = useCallback(
    (code: string) => {
      if (aliases.indicators[code]) return aliases.indicators[code]
      // 预测虚拟指标：saturated_fat_pred → 饱和脂肪（预测）
      if (code.endsWith('_pred')) {
        const base = code.slice(0, -5)
        const baseName = aliases.indicators[base]
          || PRED_TARGET_NAMES[base]
          || base
        return `${baseName}（预测）`
      }
      return code
    },
    [aliases.indicators]
  )

  return { aliases, productStatus, specLimits, loading, getIndicatorName }
}
