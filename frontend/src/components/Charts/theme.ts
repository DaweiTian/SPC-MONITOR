import type { EChartsOption } from 'echarts'
import { getChartPalette } from '../../contexts/ThemeContext'

export function buildChartTheme(): Partial<EChartsOption> {
  const p = getChartPalette()
  return {
    backgroundColor: 'transparent',
    textStyle: { color: p.textSecondary, fontFamily: 'PingFang SC, Microsoft YaHei, sans-serif' },
    grid: { left: 60, right: 30, top: 30, bottom: 40 },
    xAxis: {
      axisLine: { lineStyle: { color: p.split } },
      axisLabel: { color: p.axis, fontSize: 11 },
      splitLine: { lineStyle: { color: p.split } },
    },
    yAxis: {
      axisLine: { lineStyle: { color: p.split } },
      axisLabel: { color: p.axis, fontSize: 11 },
      splitLine: { lineStyle: { color: p.split } },
    },
  }
}

export function buildTooltipStyle() {
  const p = getChartPalette()
  return {
    backgroundColor: p.tooltipBg,
    borderColor: p.tooltipBorder,
    textStyle: { color: p.text },
  }
}

/** 主题系列色：页面图表请用 palette 取色，勿写死 hex */
export function chartsPalette() {
  const p = getChartPalette()
  return {
    primary: p.primary,
    secondary: p.secondary,
    success: p.success,
    warning: p.warning,
    danger: p.danger,
    info: p.info,
    series: [p.primary, p.secondary, p.success, p.warning, p.info],
  }
}

/** 兼容旧导入：展开时求值当前主题 */
export const chartTheme: Partial<EChartsOption> = buildChartTheme()
export const tooltipStyle = buildTooltipStyle()
