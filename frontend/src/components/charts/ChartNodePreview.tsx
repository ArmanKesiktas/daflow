import { memo, useMemo } from 'react'
import { useTheme } from '../../hooks/useTheme'
import type { EChartsOption, LanguageCode, ThemeMode } from '../../lib/dashboard/dashboardSchema'
import EChartsRenderer from './EChartsRenderer'

type ChartNodePreviewProps = {
  type: string
  language?: LanguageCode
}

const AXIS_CATEGORIES = ['A', 'B', 'C', 'D', 'E']
const SERIES_A = [42, 68, 54, 82, 61]
const SERIES_B = [28, 44, 39, 58, 47]
const SERIES_C = [18, 29, 34, 22, 31]
const PIE_DATA = [
  { name: 'North', value: 42 },
  { name: 'South', value: 28 },
  { name: 'East', value: 18 },
  { name: 'West', value: 12 },
]

/** Base option shared by ALL chart types — no axes/grid. */
function baseOption(theme: ThemeMode): EChartsOption {
  const textColor = theme === 'dark' ? '#E5E7EB' : '#1D1D1F'
  return {
    animation: false,
    tooltip: { show: false },
    legend: { show: false },
    backgroundColor: 'transparent',
    textStyle: { color: textColor },
  }
}

/** Cartesian option — adds grid + xAxis + yAxis. Use only for chart types that need cartesian coords. */
function cartesianOption(theme: ThemeMode): EChartsOption {
  const splitLine = theme === 'dark' ? 'rgba(255,255,255,0.08)' : 'rgba(29,29,31,0.08)'
  return {
    ...baseOption(theme),
    grid: { left: 8, right: 8, top: 10, bottom: 10, containLabel: false },
    xAxis: {
      show: false,
      type: 'category',
      data: AXIS_CATEGORIES,
      splitLine: { show: false },
      axisLine: { lineStyle: { color: splitLine } },
    },
    yAxis: {
      show: false,
      type: 'value',
      splitLine: { lineStyle: { color: splitLine } },
    },
  }
}

function seriesColor(theme: ThemeMode) {
  return theme === 'dark'
    ? ['#0A84FF', '#30D158', '#BF5AF2', '#FF9F0A', '#64D2FF']
    : ['#0071E3', '#34C759', '#BF5AF2', '#F5A623', '#5AC8FA']
}

function makePreviewOption(type: string, theme: ThemeMode): EChartsOption {
  const colors = seriesColor(theme)

  // Non-cartesian chart types use plain baseOption (no axes/grid).
  switch (type) {
    case 'pie_chart':
      return { ...baseOption(theme), color: colors, series: [{ type: 'pie', radius: '70%', center: ['50%', '52%'], label: { show: false }, data: PIE_DATA }] }
    case 'donut_chart':
      return { ...baseOption(theme), color: colors, series: [{ type: 'pie', radius: ['38%', '70%'], center: ['50%', '52%'], label: { show: false }, data: PIE_DATA }] }
    case 'sunburst':
      return {
        ...baseOption(theme),
        color: colors,
        series: [{
          type: 'sunburst',
          radius: ['10%', '78%'],
          center: ['50%', '52%'],
          label: { show: false },
          data: [
            { name: 'A', value: 6, children: [{ name: 'A1', value: 3 }, { name: 'A2', value: 2 }] },
            { name: 'B', value: 4, children: [{ name: 'B1', value: 2 }, { name: 'B2', value: 2 }] },
          ],
        }],
      }
    case 'alluvial_diagram':
      return {
        ...baseOption(theme),
        color: colors,
        series: [{
          type: 'sankey',
          left: 8,
          right: 8,
          top: 16,
          bottom: 16,
          nodeWidth: 10,
          nodeGap: 8,
          label: { show: false },
          data: ['A', 'B', 'C', 'D', 'E'].map((name) => ({ name })),
          links: [
            { source: 'A', target: 'C', value: 3 },
            { source: 'A', target: 'D', value: 2 },
            { source: 'B', target: 'D', value: 4 },
            { source: 'C', target: 'E', value: 3 },
            { source: 'D', target: 'E', value: 5 },
          ],
        }],
      }
    case 'radar_chart':
      return {
        ...baseOption(theme),
        color: colors,
        radar: { radius: '64%', indicator: AXIS_CATEGORIES.map((name) => ({ name, max: 100 })), axisName: { show: false } },
        series: [{ type: 'radar', data: [{ value: [72, 48, 86, 64, 58] }] }],
      }
    case 'polar_area_chart':
      return {
        ...baseOption(theme),
        color: colors,
        angleAxis: { show: false, type: 'category', data: AXIS_CATEGORIES },
        radiusAxis: { show: false },
        polar: { radius: '72%' },
        series: [{ type: 'bar', coordinateSystem: 'polar', data: SERIES_A, roundCap: true }],
      }
    case 'word_cloud':
    case 'treemap':
      return {
        ...baseOption(theme),
        color: colors,
        series: [{
          type: 'treemap',
          breadcrumb: { show: false },
          roam: false,
          label: { show: type === 'word_cloud', fontWeight: 700 },
          data: type === 'word_cloud'
            ? [{ name: 'Sales', value: 44 }, { name: 'Growth', value: 30 }, { name: 'Region', value: 22 }, { name: 'KPI', value: 18 }]
            : PIE_DATA,
        }],
      }
    case 'kpi_card':
    case 'stat_card':
    case 'duplicate_rate_card': {
      const value = type === 'duplicate_rate_card' ? 5 : type === 'kpi_card' ? 74 : 86
      const name = type === 'duplicate_rate_card' ? 'Dup' : type === 'kpi_card' ? 'KPI' : 'Score'
      return {
        ...baseOption(theme),
        color: colors,
        series: [{
          type: 'gauge',
          min: 0,
          max: 100,
          radius: '82%',
          progress: { show: true, width: 9 },
          axisLine: { lineStyle: { width: 9 } },
          axisTick: { show: false },
          splitLine: { show: false },
          axisLabel: { show: false },
          pointer: { show: false },
          detail: { valueAnimation: false, fontSize: 22, offsetCenter: [0, '8%'] },
          data: [{ value, name }],
        }],
      }
    }
    case 'correlation_network':
    case 'network_diagram':
    case 'circular_graph':
      return {
        ...baseOption(theme),
        color: colors,
        series: [graphSeries(type === 'network_diagram' ? 'force' : 'circular', colors)],
      }
  }

  // Cartesian chart types from here down.
  const option = cartesianOption(theme)
  switch (type) {
    case 'clustered_bar_chart':
      return { ...option, color: colors, series: [
        { type: 'bar', data: SERIES_A, barWidth: 10, itemStyle: { borderRadius: 4 } },
        { type: 'bar', data: SERIES_B, barWidth: 10, itemStyle: { borderRadius: 4 } },
        { type: 'bar', data: SERIES_C, barWidth: 10, itemStyle: { borderRadius: 4 } },
      ] }
    case 'stacked_bar_chart':
      return { ...option, color: colors, series: [
        { type: 'bar', stack: 'total', data: SERIES_A.map((v) => Math.round(v * 0.45)), barWidth: 18, itemStyle: { borderRadius: [4, 4, 0, 0] } },
        { type: 'bar', stack: 'total', data: SERIES_B.map((v) => Math.round(v * 0.5)), barWidth: 18 },
        { type: 'bar', stack: 'total', data: SERIES_C, barWidth: 18 },
      ] }
    case 'overlapping_bars':
      return { ...option, color: colors, series: [
        { type: 'bar', data: SERIES_A, barWidth: 22, barGap: '-70%', itemStyle: { opacity: 0.48, borderRadius: 6 } },
        { type: 'bar', data: SERIES_B.map((v) => v + 12), barWidth: 22, itemStyle: { opacity: 0.66, borderRadius: 6 } },
      ] }
    case 'horizontal_bar_chart':
      return {
        ...option,
        color: colors,
        grid: { left: 16, right: 12, top: 16, bottom: 10 },
        xAxis: { show: false, type: 'value' },
        yAxis: { show: false, type: 'category', data: AXIS_CATEGORIES },
        series: [{ type: 'bar', data: SERIES_A, barWidth: 13, itemStyle: { borderRadius: 7 } }],
      }
    case 'dumbbell_chart':
      return {
        ...option,
        color: colors,
        xAxis: { show: false, type: 'value', min: 0, max: 100 },
        yAxis: { show: false, type: 'category', data: ['A', 'B', 'C', 'D'] },
        series: [{ type: 'line', data: [[25, 'A'], [72, 'A'], [34, 'B'], [84, 'B'], [18, 'C'], [62, 'C'], [44, 'D'], [92, 'D']], lineStyle: { width: 3 }, symbolSize: 7 }],
      }
    case 'diverging_bar_chart':
      return {
        ...option,
        color: colors,
        xAxis: { show: false, type: 'value', min: -70, max: 70 },
        yAxis: { show: false, type: 'category', data: AXIS_CATEGORIES },
        series: [{ type: 'bar', data: [-42, 38, -58, 64, -26], barWidth: 13, itemStyle: { borderRadius: 7 } }],
      }
    case 'small_multiples':
      return {
        ...option,
        color: colors,
        grid: [
          { left: '8%', top: '12%', width: '36%', height: '30%' },
          { right: '8%', top: '12%', width: '36%', height: '30%' },
          { left: '8%', bottom: '12%', width: '36%', height: '30%' },
          { right: '8%', bottom: '12%', width: '36%', height: '30%' },
        ],
        xAxis: [0, 1, 2, 3].map((gridIndex) => ({ show: false, type: 'category', gridIndex, data: ['A', 'B', 'C'] })),
        yAxis: [0, 1, 2, 3].map((gridIndex) => ({ show: false, type: 'value', gridIndex })),
        series: [0, 1, 2, 3].map((index) => ({ type: 'bar', xAxisIndex: index, yAxisIndex: index, data: [24 + index * 6, 52 - index * 4, 36 + index * 5], barWidth: 8 })),
      }
    case 'line_chart':
      return { ...option, color: colors, series: [{ type: 'line', data: SERIES_A, smooth: true, symbolSize: 4, lineStyle: { width: 4 } }] }
    case 'area_chart':
      return { ...option, color: colors, series: [{ type: 'line', data: SERIES_A, smooth: true, symbol: 'none', areaStyle: { opacity: 0.22 }, lineStyle: { width: 4 } }] }
    case 'dual_axis_chart':
      return { ...option, color: colors, yAxis: [{ show: false, type: 'value' }, { show: false, type: 'value' }], series: [
        { type: 'line', data: SERIES_A, smooth: true, yAxisIndex: 0, symbolSize: 4 },
        { type: 'bar', data: SERIES_B, yAxisIndex: 1, barWidth: 12, itemStyle: { borderRadius: 5 } },
      ] }
    case 'stream_graph':
      return { ...option, color: colors, series: [
        { type: 'line', stack: 'total', smooth: true, symbol: 'none', areaStyle: {}, data: [12, 34, 28, 50, 42] },
        { type: 'line', stack: 'total', smooth: true, symbol: 'none', areaStyle: {}, data: [22, 18, 37, 24, 33] },
        { type: 'line', stack: 'total', smooth: true, symbol: 'none', areaStyle: {}, data: [18, 29, 21, 34, 27] },
      ] }
    case 'connected_scatter_plot':
      return { ...option, color: colors, xAxis: { show: false, type: 'value' }, series: [{ type: 'line', data: [[0, 30], [1, 72], [2, 46], [3, 82], [4, 58], [5, 88]], symbolSize: 7, lineStyle: { type: 'dashed', width: 3 } }] }
    case 'slope_chart':
      return { ...option, color: colors, xAxis: { show: false, type: 'category', data: ['Start', 'End'] }, series: [
        { type: 'line', data: [24, 68], symbolSize: 6 },
        { type: 'line', data: [58, 42], symbolSize: 6 },
        { type: 'line', data: [38, 84], symbolSize: 6 },
      ] }
    case 'scatter_plot':
      return { ...option, color: colors, xAxis: { show: false, type: 'value' }, series: [{ type: 'scatter', symbolSize: 9, data: [[12, 22], [24, 48], [35, 32], [46, 72], [58, 54], [72, 88], [86, 36]] }] }
    case 'bubble_chart':
      return { ...option, color: colors, xAxis: { show: false, type: 'value' }, series: [{ type: 'scatter', data: [[12, 22, 12], [28, 48, 24], [45, 32, 14], [62, 72, 30], [78, 54, 20]], symbolSize: (value: unknown) => Array.isArray(value) ? Number(value[2]) : 12 }] }
    case 'heatmap':
      return { ...option, color: colors, grid: { left: 24, right: 24, top: 20, bottom: 20 }, xAxis: { show: false, type: 'category', data: ['A', 'B', 'C', 'D'] }, yAxis: { show: false, type: 'category', data: ['A', 'B', 'C', 'D'] }, visualMap: { show: false, min: -1, max: 1, inRange: { color: [colors[4], 'rgba(255,255,255,0.18)', colors[0]] } }, series: [{ type: 'heatmap', data: [[0, 0, 1], [1, 0, 0.7], [2, 0, -0.2], [3, 0, 0.4], [0, 1, 0.7], [1, 1, 1], [2, 1, -0.5], [3, 1, 0.1], [0, 2, -0.2], [1, 2, -0.5], [2, 2, 1], [3, 2, 0.8], [0, 3, 0.4], [1, 3, 0.1], [2, 3, 0.8], [3, 3, 1]] }] }
    case 'histogram':
      return { ...option, color: colors, xAxis: { show: false, type: 'category', data: ['0', '1', '2', '3', '4', '5', '6'] }, series: [{ type: 'bar', barWidth: '84%', data: [12, 22, 48, 68, 43, 24, 10], itemStyle: { borderRadius: [5, 5, 0, 0] } }] }
    case 'box_plot':
      return { ...option, color: colors, xAxis: { show: false, type: 'category', data: ['A', 'B', 'C'] }, series: [{ type: 'boxplot', data: [[18, 32, 48, 66, 82], [22, 36, 52, 71, 88], [12, 28, 41, 58, 76]] }] }
    case 'violin_plot':
      return { ...option, color: colors, xAxis: { show: false, type: 'value', min: 0, max: 100 }, yAxis: { show: false, type: 'category', data: ['A', 'B', 'C'] }, series: [{ type: 'line', smooth: true, symbol: 'none', areaStyle: { opacity: 0.26 }, data: [[18, 0], [32, 1], [51, 2], [68, 1], [82, 0]] }] }
    case 'beeswarm_plot':
      return { ...option, color: colors, xAxis: { show: false, type: 'value' }, series: [{ type: 'scatter', symbolSize: 8, data: [[8, 40], [15, 48], [23, 42], [31, 62], [42, 58], [54, 74], [63, 68], [72, 82], [83, 76]] }] }
    case 'density_heatmap':
      return { ...option, color: colors, xAxis: { show: false, type: 'category', data: ['A', 'B', 'C', 'D', 'E'] }, yAxis: { show: false, type: 'category', data: ['1', '2', '3', '4'] }, visualMap: { show: false, min: 0, max: 10, inRange: { color: ['rgba(10,132,255,0.12)', colors[0], colors[3]] } }, series: [{ type: 'heatmap', data: Array.from({ length: 20 }, (_, i) => [i % 5, Math.floor(i / 5), [2, 4, 7, 9, 5, 3, 8, 10, 6, 4, 1, 5, 9, 7, 3, 2, 4, 6, 5, 1][i]]) }] }
    case 'convex_hull_chart':
      return { ...option, color: colors, xAxis: { show: false, type: 'value' }, series: [{ type: 'scatter', symbolSize: 8, data: [[12, 24], [24, 52], [36, 38], [52, 72], [68, 58], [82, 84]] }, { type: 'line', data: [[10, 20], [52, 76], [86, 84], [72, 48], [22, 18], [10, 20]], symbol: 'none', areaStyle: { opacity: 0.12 }, lineStyle: { width: 2 } }] }
    case 'parallel_coordinates':
      return { ...baseOption(theme), color: colors, parallelAxis: [0, 1, 2, 3].map((dim) => ({ dim, show: false })), parallel: { left: 14, right: 14, top: 18, bottom: 18 }, series: [{ type: 'parallel', lineStyle: { width: 2 }, data: [[12, 44, 28, 70], [34, 20, 76, 48], [58, 72, 34, 82], [80, 54, 66, 30]] }] }
    case 'kpi_grid':
      return { ...option, color: colors, series: [{ type: 'bar', data: [42, 88, 67, 31], barWidth: 18, itemStyle: { borderRadius: 5 } }] }
    case 'missing_values_bar':
      return { ...option, color: colors, xAxis: { show: false, type: 'value' }, yAxis: { show: false, type: 'category', data: ['A', 'B', 'C', 'D'] }, series: [{ type: 'bar', data: [12, 44, 28, 8], barWidth: 12, itemStyle: { borderRadius: 6 } }] }
    case 'dot_map':
    case 'bubble_map':
    case 'cartogram':
    case 'dorling_cartogram':
      return { ...option, color: colors, xAxis: { show: false, type: 'value', min: 0, max: 100 }, yAxis: { show: false, type: 'value', min: 0, max: 100 }, series: [{ type: 'scatter', symbolSize: type === 'dot_map' ? 8 : (v: unknown) => Array.isArray(v) ? Number(v[2]) : 16, data: [[18, 62, 14], [35, 44, 22], [58, 70, 30], [76, 38, 18], [88, 56, 26]] }] }
    case 'choropleth_map':
      return { ...option, color: colors, xAxis: { show: false, type: 'category', data: ['A', 'B', 'C', 'D'] }, yAxis: { show: false, type: 'category', data: ['1', '2', '3'] }, visualMap: { show: false, min: 0, max: 9, inRange: { color: ['rgba(10,132,255,0.18)', colors[0], colors[2]] } }, series: [{ type: 'heatmap', data: [[0, 0, 3], [1, 0, 7], [2, 0, 4], [3, 0, 9], [0, 1, 6], [1, 1, 2], [2, 1, 8], [3, 1, 5], [0, 2, 4], [1, 2, 8], [2, 2, 3], [3, 2, 6]] }] }
    case 'connection_map':
      return { ...option, color: colors, xAxis: { show: false, type: 'value', min: 0, max: 100 }, yAxis: { show: false, type: 'value', min: 0, max: 100 }, series: [{ type: 'lines', coordinateSystem: 'cartesian2d', polyline: false, lineStyle: { width: 3, opacity: 0.55, curveness: 0.3 }, data: [{ coords: [[18, 60], [82, 72]] }, { coords: [[28, 32], [74, 48]] }] }, { type: 'scatter', symbolSize: 9, data: [[18, 60], [82, 72], [28, 32], [74, 48]] }] }
    case 'arc_diagram':
      return { ...option, color: colors, xAxis: { show: false, type: 'category', data: AXIS_CATEGORIES }, yAxis: { show: false, type: 'value', min: 0, max: 100 }, series: [{ type: 'lines', coordinateSystem: 'cartesian2d', lineStyle: { width: 3, curveness: 0.45, opacity: 0.6 }, data: [{ coords: [['A', 10], ['C', 10]] }, { coords: [['B', 10], ['E', 10]] }, { coords: [['C', 10], ['D', 10]] }] }, { type: 'scatter', symbolSize: 8, data: [['A', 10], ['B', 10], ['C', 10], ['D', 10], ['E', 10]] }] }
    case 'time_based_network_diagram':
      return { ...option, color: colors, xAxis: { show: false, type: 'category', data: ['t1', 't2', 't3', 't4'] }, yAxis: { show: false, type: 'value' }, series: [{ type: 'line', data: [32, 68, 46, 84], symbolSize: 10, lineStyle: { width: 4 } }, { type: 'scatter', data: [46, 28, 74, 52], symbolSize: 8 }] }
    case 'bar_chart':
    default:
      return { ...option, color: colors, series: [{ type: 'bar', data: SERIES_A, barWidth: 18, itemStyle: { borderRadius: [6, 6, 0, 0] } }] }
  }
}

function graphSeries(layout: 'force' | 'circular', colors: string[]) {
  return {
    type: 'graph',
    layout,
    roam: false,
    label: { show: false },
    force: { repulsion: 80, edgeLength: 36 },
    circular: { rotateLabel: false },
    data: ['Sales', 'Profit', 'Cost', 'Region', 'Segment', 'Date'].map((name, index) => ({
      name,
      value: 10 + index,
      symbolSize: index === 1 ? 22 : 15,
      itemStyle: { color: colors[index % colors.length] },
    })),
    links: [
      { source: 'Sales', target: 'Profit' },
      { source: 'Sales', target: 'Region' },
      { source: 'Cost', target: 'Profit' },
      { source: 'Segment', target: 'Region' },
      { source: 'Date', target: 'Sales' },
    ],
    lineStyle: { opacity: 0.42, width: 2 },
  }
}

const ChartNodePreview = memo(function ChartNodePreview({ type, language = 'en' }: ChartNodePreviewProps) {
  const { theme } = useTheme()
  const themeMode: ThemeMode = theme === 'dark' ? 'dark' : 'light'
  const option = useMemo(() => makePreviewOption(type, themeMode), [type, themeMode])

  return (
    <EChartsRenderer
      option={option}
      theme={themeMode}
      language={language}
      height="100%"
      minHeight={0}
      className="h-full w-full"
    />
  )
})

export default ChartNodePreview
