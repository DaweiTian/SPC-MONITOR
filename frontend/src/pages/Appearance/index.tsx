import React, { useEffect, useState } from 'react'
import { useTheme, type AppTheme } from '../../contexts/ThemeContext'
import styles from './Appearance.module.css'

type WidgetTheme = 'sci-fi' | 'fresh' | 'business'

const WIDGET_THEMES: { id: WidgetTheme; name: string; desc: string; swatch: string[] }[] = [
  { id: 'sci-fi', name: '科幻深色', desc: '半透明深色科技感', swatch: ['#0a0e1a', '#00d4ff', '#8b5cf6'] },
  { id: 'fresh', name: '清新浅色', desc: '清爽绿意半透明', swatch: ['#f0f7f4', '#14a085', '#2f80ed'] },
  { id: 'business', name: '商务浅色', desc: '沉稳浅灰蓝风格', swatch: ['#f4f6f9', '#1c2740', '#2563eb'] },
]

const WIDGET_THEME_KEY = 'ft1_widget_theme'
const WIDGET_OPACITY_KEY = 'widget_opacity'

function normalizeWidgetTheme(v: string | null): WidgetTheme {
  return v === 'fresh' || v === 'business' ? v : 'sci-fi'
}

function applyWidgetTheme(theme: WidgetTheme) {
  try {
    localStorage.setItem(WIDGET_THEME_KEY, theme)
  } catch { /* ignore */ }
  // 同步给桌面小组件（同域 localStorage / 自定义事件）
  try {
    window.dispatchEvent(new CustomEvent('ft1-widget-theme', { detail: theme }))
  } catch { /* ignore */ }
}

export const AppearanceSettings: React.FC = () => {
  const { theme, setTheme, themeOptions } = useTheme()
  const [widgetTheme, setWidgetTheme] = useState<WidgetTheme>(() => {
    try {
      return normalizeWidgetTheme(localStorage.getItem(WIDGET_THEME_KEY))
    } catch {
      return 'sci-fi'
    }
  })
  const [widgetOpacity, setWidgetOpacity] = useState(() => {
    try {
      return Number(localStorage.getItem(WIDGET_OPACITY_KEY) || '88')
    } catch {
      return 88
    }
  })

  useEffect(() => {
    applyWidgetTheme(widgetTheme)
  }, [widgetTheme])

  useEffect(() => {
    try {
      localStorage.setItem(WIDGET_OPACITY_KEY, String(widgetOpacity))
    } catch { /* ignore */ }
    try {
      window.dispatchEvent(new CustomEvent('ft1-widget-opacity', { detail: widgetOpacity }))
    } catch { /* ignore */ }
  }, [widgetOpacity])

  return (
    <div className={styles.page}>
      <div className={styles.card}>
        <div className={styles.cardHeader}>
          <span className={styles.cardTitle}>
            <span className={styles.cardTitleDot} />
            主界面主题
          </span>
        </div>
        <div className={styles.cardBody}>
          <p className={styles.hint}>
            选择主界面风格，切换后立即生效并自动记忆，不影响已采集数据与业务配置。
          </p>
          <div className={styles.themeGrid}>
            {themeOptions.map((opt) => {
              const active = theme === opt.id
              return (
                <button
                  key={opt.id}
                  type="button"
                  className={`${styles.themeCard} ${active ? styles.themeCardActive : ''}`}
                  onClick={() => setTheme(opt.id as AppTheme)}
                  aria-pressed={active}
                >
                  <div className={styles.swatchRow}>
                    {opt.swatch.map((c) => (
                      <span key={c} className={styles.swatch} style={{ background: c }} />
                    ))}
                  </div>
                  <div className={styles.themeName}>{opt.name}</div>
                  <div className={styles.themeDesc}>{opt.desc}</div>
                  {active && <div className={styles.themeCurrent}>✓ 当前使用</div>}
                </button>
              )
            })}
          </div>
        </div>
      </div>

      <div className={styles.card}>
        <div className={styles.cardHeader}>
          <span className={styles.cardTitle}>
            <span className={styles.cardTitleDot} />
            桌面小组件主题
          </span>
        </div>
        <div className={styles.cardBody}>
          <p className={styles.hint}>
            桌面半透明小组件可独立配色，与主界面主题互不影响，方便悬浮监控。
          </p>
          <div className={styles.themeGrid}>
            {WIDGET_THEMES.map((opt) => {
              const active = widgetTheme === opt.id
              return (
                <button
                  key={opt.id}
                  type="button"
                  className={`${styles.themeCard} ${active ? styles.themeCardActive : ''}`}
                  onClick={() => setWidgetTheme(opt.id)}
                  aria-pressed={active}
                >
                  <div className={styles.swatchRow}>
                    {opt.swatch.map((c) => (
                      <span key={c} className={styles.swatch} style={{ background: c }} />
                    ))}
                  </div>
                  <div className={styles.themeName}>{opt.name}</div>
                  <div className={styles.themeDesc}>{opt.desc}</div>
                  {active && <div className={styles.themeCurrent}>✓ 当前使用</div>}
                </button>
              )
            })}
          </div>

          <div className={styles.opacityRow}>
            <label className={styles.opacityLabel} htmlFor="widget-opacity">
              小组件背景不透明度
            </label>
            <input
              id="widget-opacity"
              type="range"
              min={40}
              max={100}
              value={widgetOpacity}
              onChange={(e) => setWidgetOpacity(Number(e.target.value))}
              className={styles.opacitySlider}
            />
            <span className={styles.opacityValue}>{widgetOpacity}%</span>
          </div>
          <p className={styles.hint}>
            打开桌面小组件后，主题与透明度会自动应用；也可在小组件面板中再调透明度。
          </p>
        </div>
      </div>
    </div>
  )
}

export default AppearanceSettings
