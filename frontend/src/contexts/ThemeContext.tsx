import { createContext, useCallback, useContext, useLayoutEffect, useMemo, useState, type ReactNode } from 'react'

export type AppTheme = 'sci-fi' | 'fresh' | 'business'

export const THEME_OPTIONS: { id: AppTheme; name: string; desc: string; swatch: string[] }[] = [
  {
    id: 'sci-fi',
    name: '科幻风格',
    desc: '深色科技感，适合监控大屏',
    swatch: ['#0a0e1a', '#00d4ff', '#8b5cf6'],
  },
  {
    id: 'fresh',
    name: '清新风格',
    desc: '浅色绿意，轻快舒缓',
    swatch: ['#f0f7f4', '#14a085', '#2f80ed'],
  },
  {
    id: 'business',
    name: '商务正式',
    desc: '沉稳专业，适合正式汇报',
    swatch: ['#f4f6f9', '#1c2740', '#2563eb'],
  },
]

const STORAGE_KEY = 'ft1_app_theme'

interface ThemeContextValue {
  theme: AppTheme
  setTheme: (theme: AppTheme) => void
  themeOptions: typeof THEME_OPTIONS
}

const ThemeContext = createContext<ThemeContextValue | null>(null)

function normalizeTheme(value: string | null): AppTheme {
  if (value === 'fresh' || value === 'business' || value === 'sci-fi') return value
  return 'sci-fi'
}

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [theme, setThemeState] = useState<AppTheme>(() => {
    try {
      return normalizeTheme(localStorage.getItem(STORAGE_KEY))
    } catch {
      return 'sci-fi'
    }
  })

  useLayoutEffect(() => {
    document.documentElement.dataset.theme = theme
    try {
      localStorage.setItem(STORAGE_KEY, theme)
    } catch {
      /* ignore */
    }
  }, [theme])

  const setTheme = useCallback((next: AppTheme) => {
    setThemeState(normalizeTheme(next))
  }, [])

  const value = useMemo(
    () => ({ theme, setTheme, themeOptions: THEME_OPTIONS }),
    [theme, setTheme],
  )

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>
}

export function useTheme(): ThemeContextValue {
  const ctx = useContext(ThemeContext)
  if (!ctx) throw new Error('useTheme must be used within ThemeProvider')
  return ctx
}

/** 读取当前 CSS 变量色值（供 ECharts 等使用） */
export function cssVar(name: string, fallback = '#00d4ff'): string {
  if (typeof window === 'undefined') return fallback
  const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim()
  return v || fallback
}

export function getChartPalette() {
  return {
    primary: cssVar('--chart-1'),
    secondary: cssVar('--chart-2'),
    success: cssVar('--chart-3'),
    warning: cssVar('--chart-warn'),
    danger: cssVar('--chart-danger'),
    info: cssVar('--chart-5'),
    axis: cssVar('--chart-axis'),
    split: cssVar('--chart-split'),
    text: cssVar('--text-primary'),
    textSecondary: cssVar('--text-secondary'),
    tooltipBg: cssVar('--chart-tooltip-bg'),
    tooltipBorder: cssVar('--chart-tooltip-border'),
  }
}

/** 主题变化时返回新 token，可作为 useMemo 依赖 */
export function useThemeToken(): string {
  const { theme } = useTheme()
  return theme
}
