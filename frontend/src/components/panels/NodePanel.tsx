import { useState } from 'react'
import type { NodeCategory } from '../../types/workflow'
import { useI18n, type TranslationKey } from '../../i18n'
import { CHART_DEFINITIONS } from '../../utils/chartCatalog'
import type { DashboardLang } from '../../utils/dashboardEnhancements'
import ChartNodePreview from '../charts/ChartNodePreview'

export interface NodeDefinition {
  type: string
  labelKey?: TranslationKey
  descKey?: TranslationKey
  label: string   // kept for compat (default English)
  icon: string
  category: NodeCategory
  description: string  // kept for compat (default English)
  defaultConfig: Record<string, unknown>
}

export const NODE_DEFINITIONS: NodeDefinition[] = [
  // ── Source ──────────────────────────────────────────────────
  {
    type: 'file_upload',
    labelKey: 'fileUpload', descKey: 'descFileUpload',
    label: 'File Upload', icon: '↑', category: 'source',
    description: 'Load CSV or Excel dataset',
    defaultConfig: { storage_path: '', file_id: '', filename: '' },
  },
  {
    type: 'database_query',
    label: 'Database Query', icon: 'DB', category: 'source',
    description: 'Pull rows from PostgreSQL or Supabase table',
    defaultConfig: {
      connection_mode: 'connector',
      connector_id: '',
      db_type: 'postgresql',
      query: 'select * from your_table limit 1000',
      row_limit: 10000,
    },
  },

  // ── Preparation ─────────────────────────────────────────────
  {
    type: 'column_type_detection',
    labelKey: 'columnTypes', descKey: 'descColumnTypes',
    label: 'Column Types', icon: 'T', category: 'preparation',
    description: 'Detect semantic column types',
    defaultConfig: { categorical_threshold: 50, try_parse_dates: true },
  },
  {
    type: 'missing_value',
    labelKey: 'missingValues', descKey: 'descMissingValues',
    label: 'Missing Values', icon: '○', category: 'preparation',
    description: 'Analyse and impute missing data',
    defaultConfig: { strategy: 'report_only', columns: [] },
  },
  {
    type: 'duplicate_detection',
    labelKey: 'duplicates', descKey: 'descDuplicates',
    label: 'Duplicates', icon: '⊟', category: 'preparation',
    description: 'Find and remove duplicate rows',
    defaultConfig: { subset: [], keep: 'first', drop: false },
  },
  {
    type: 'filter_rows',
    labelKey: 'filterRows', descKey: 'descFilterRows',
    label: 'Filter Rows', icon: '⊃', category: 'preparation',
    description: 'Filter rows by condition',
    defaultConfig: { column: '', operator: '==', value: '' },
  },
  {
    type: 'join_node',
    label: 'Join', icon: '⋈', category: 'preparation' as NodeCategory,
    description: 'Merge two DataFrames by matching columns',
    defaultConfig: { how: 'inner', keyPairs: [], suffixes: ['_x', '_y'], dismissedSuggestions: [] },
  },

  // ── Analysis ────────────────────────────────────────────────
  {
    type: 'statistics',
    labelKey: 'statistics', descKey: 'descStatistics',
    label: 'Statistics', icon: 'σ', category: 'analysis',
    description: 'Mean, std, skewness, kurtosis',
    defaultConfig: { columns: [] },
  },
  {
    type: 'anomaly_detection',
    labelKey: 'anomalyDetection', descKey: 'descAnomalyDetection',
    label: 'Anomaly Detection', icon: '△', category: 'analysis',
    description: 'IQR, Z-Score or Isolation Forest',
    defaultConfig: { method: 'iqr', iqr_multiplier: 1.5, zscore_threshold: 3.0, contamination: 0.05, columns: [] },
  },
  {
    type: 'ccsg_sg_anomaly',
    label: 'CCSG-SG', icon: 'C', category: 'analysis',
    description: 'Conformal copula surprise with stability gating',
    defaultConfig: { window: 30, beta: 8.0, tau: 1.0, threshold: 2.0, ridge: 0.000001, columns: [] },
  },
  {
    type: 'correlation',
    labelKey: 'correlation', descKey: 'descCorrelation',
    label: 'Correlation', icon: 'ρ', category: 'analysis',
    description: 'Correlation matrix and strong pairs',
    defaultConfig: { method: 'pearson', threshold: 0.7, columns: [] },
  },
  {
    type: 'distribution',
    labelKey: 'distribution', descKey: 'descDistribution',
    label: 'Distribution', icon: '∿', category: 'analysis',
    description: 'Histogram, KDE & normality tests',
    defaultConfig: { bins: 20, columns: [] },
  },
  {
    type: 'time_series',
    label: 'Time Series', icon: '~', category: 'analysis',
    description: 'Trend and rolling forecast',
    defaultConfig: { date_column: '', value_column: '', window: 7, forecast_periods: 0, method: 'rolling', freq: 'auto' },
  },

  // ── Big Data Nodes ─────────────────────────────────────────
  {
    type: 'chunk_processing',
    labelKey: 'chunkProcessing', descKey: 'descChunkProcessing',
    label: 'Chunk Processing', icon: '▤', category: 'big_data',
    description: 'Process large tables in row chunks',
    defaultConfig: { chunk_size: 10000 },
  },
  {
    type: 'mapreduce_aggregation',
    labelKey: 'mapReduceAggregation', descKey: 'descMapReduceAggregation',
    label: 'MapReduce Aggregation', icon: 'MR', category: 'big_data',
    description: 'Map and reduce grouped aggregates',
    defaultConfig: { chunk_size: 10000, group_column: '', value_column: '', reducer: 'sum' },
  },
  {
    type: 'spark_groupby',
    labelKey: 'sparkGroupBy', descKey: 'descSparkGroupBy',
    label: 'Spark-like GroupBy', icon: 'S', category: 'big_data',
    description: 'Partitioned Spark-style groupBy',
    defaultConfig: { group_columns: [], aggregate_columns: [], aggregation: 'sum', partitions: 4 },
  },
  {
    type: 'large_dataset_profiler',
    labelKey: 'largeDatasetProfiler', descKey: 'descLargeDatasetProfiler',
    label: 'Large Dataset Profiler', icon: 'LP', category: 'big_data',
    description: 'Profile scale, memory, missingness',
    defaultConfig: { sample_size: 5000 },
  },

  // ── Utility ─────────────────────────────────────────────────
  {
    type: 'route_node',
    labelKey: 'routeNode', descKey: 'descRouteNode',
    label: 'Route Node', icon: 'R', category: 'utility',
    description: 'Collect branches and pass results onward',
    defaultConfig: { mode: 'merge' },
  },
  {
    type: 'code_sql',
    label: 'SQL Query', icon: '⌨', category: 'utility',
    description: 'Write SQL against upstream data',
    defaultConfig: { query: 'SELECT * FROM input_data LIMIT 100', input_node: '' },
  },

  // ── Charts ──────────────────────────────────────────────────
  ...CHART_DEFINITIONS.map((chart) => ({
    type: chart.type,
    label: chart.label,
    icon: chart.icon,
    category: 'visualization' as NodeCategory,
    description: chart.description,
    defaultConfig: { chart_type: chart.type, title: chart.label },
  })),

  // ── Machine Learning ────────────────────────────────────────
  {
    type: 'train_test_split',
    label: 'Train/Test Split', icon: '⊂', category: 'ml',
    description: 'Split data for model training',
    defaultConfig: { test_size: 0.2, random_state: 42, stratify_column: '' },
  },
  {
    type: 'ml_model',
    label: 'ML Model', icon: '◎', category: 'ml',
    description: 'Train and evaluate a model',
    defaultConfig: { task_type: 'classification', algorithm: 'random_forest_classifier', target_column: '', feature_columns: [], random_state: 42 },
  },

  // ── Output ──────────────────────────────────────────────────
  {
    type: 'dashboard',
    labelKey: 'dashboard', descKey: 'descDashboard',
    label: 'Dashboard', icon: '⊞', category: 'output',
    description: 'Visual analysis dashboard',
    defaultConfig: { title: 'Analysis Dashboard' },
  },
  {
    type: 'report',
    labelKey: 'report', descKey: 'descReport',
    label: 'Report', icon: '⊡', category: 'output',
    description: 'Generate structured PDF report',
    defaultConfig: { title: 'Data Analysis Report', include_data: false },
  },
  {
    type: 'export_output',
    label: 'Export Output', icon: '⬇', category: 'output',
    description: 'Export data to Excel, CSV, or JSON',
    defaultConfig: { format: 'xlsx', filename: 'output', columns: [], include_charts: false, include_summary: false },
  },
]

export const CATEGORIES: { key: NodeCategory; labelKey: TranslationKey; accent: string; dot: string }[] = [
  { key: 'source',      labelKey: 'source',      accent: 'text-[#0071E3]',  dot: 'bg-[#0071E3]' },
  { key: 'preparation', labelKey: 'preparation',  accent: 'text-[#F5A623]',  dot: 'bg-[#F5A623]' },
  { key: 'analysis',    labelKey: 'analysis',     accent: 'text-[#30D158]',  dot: 'bg-[#30D158]' },
  { key: 'big_data',    labelKey: 'bigData',      accent: 'text-[#00A6A6]',  dot: 'bg-[#00A6A6]' },
  { key: 'utility',     labelKey: 'utility',      accent: 'text-[#8E8E93]',  dot: 'bg-[#8E8E93]' },
  { key: 'visualization', labelKey: 'charts',     accent: 'text-[#5E5CE6]',  dot: 'bg-[#5E5CE6]' },
  { key: 'ml',          labelKey: 'ml',            accent: 'text-[#FF6B6B]',  dot: 'bg-[#FF6B6B]' },
  { key: 'output',      labelKey: 'output',       accent: 'text-[#BF5AF2]',  dot: 'bg-[#BF5AF2]' },
]

const CATEGORY_ICON_BG: Record<string, string> = {
  source:      'bg-[#0071E3]',
  preparation: 'bg-[#F5A623]',
  analysis:    'bg-[#30D158]',
  big_data:    'bg-[#00A6A6]',
  utility:     'bg-[#8E8E93]',
  visualization: 'bg-[#5E5CE6]',
  ml:          'bg-[#FF6B6B]',
  output:      'bg-[#BF5AF2]',
}

export default function NodePanel({ collapsed = false, onToggle }: { collapsed?: boolean; onToggle?: () => void }) {
  const { t, lang } = useI18n()
  const [query, setQuery] = useState('')
  const [hovered, setHovered] = useState<NodeDefinition | null>(null)
  const [selectedCategory, setSelectedCategory] = useState<NodeCategory | null>(null)

  const onCategoryDragStart = (e: React.DragEvent, category: NodeCategory) => {
    e.dataTransfer.setData('application/dataflow-category', category)
    e.dataTransfer.effectAllowed = 'move'
  }

  const matchesQuery = (def: NodeDefinition) => {
    const needle = query.trim().toLowerCase()
    if (!needle) return true
    return `${nodeLabel(def, t)} ${nodeDescription(def, t)} ${def.type}`.toLowerCase().includes(needle)
  }
  const queryActive = query.trim().length > 0
  const filteredDefinitions = NODE_DEFINITIONS.filter(matchesQuery)
  const activeCategory = queryActive ? null : selectedCategory
  const activeCategoryMeta = activeCategory ? CATEGORIES.find((category) => category.key === activeCategory) : null
  const activeDefinitions = queryActive
    ? filteredDefinitions
    : activeCategory
      ? NODE_DEFINITIONS.filter((def) => def.category === activeCategory)
      : []
  const chooseCategory = (category: NodeCategory) => {
    setSelectedCategory(category)
    if (collapsed) onToggle?.()
  }

  // ── Collapsed: icon-only strip ───────────────────────────────────────────
  if (collapsed) {
    return (
      <aside className="w-10 bg-page-bg border-r border-[var(--color-border-default)] flex flex-col items-center py-2 flex-shrink-0 transition-all duration-200">
        {/* Toggle button */}
        <button
          onClick={onToggle}
          aria-label="Expand panel"
          className="w-7 h-7 rounded-lg flex items-center justify-center text-[var(--color-text-muted)] hover:text-[var(--color-text-primary)] hover:bg-[var(--color-secondary)] transition-all mb-2"
        >
          <svg width="12" height="12" viewBox="0 0 12 12" fill="none">
            <path d="M4 2l4 4-4 4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
          </svg>
        </button>
        <div className="flex flex-col gap-1.5 items-center">
          {CATEGORIES.map(({ key, labelKey, dot }) => {
            const defs = NODE_DEFINITIONS.filter((d) => d.category === key)
            return (
              <button
                key={key}
                type="button"
                draggable
                onDragStart={(e) => onCategoryDragStart(e, key)}
                onClick={() => chooseCategory(key)}
                aria-label={`${t(labelKey)} · ${defs.length}`}
                className={`w-7 h-7 rounded-lg flex items-center justify-center transition-colors flex-shrink-0 ${
                  selectedCategory === key
                    ? 'bg-primary/[0.12]'
                    : 'hover:bg-primary/[0.08]'
                }`}
              >
                <span className={`w-3 h-3 rounded-full ${dot}`} />
              </button>
            )
          })}
        </div>
      </aside>
    )
  }

  // ── Expanded ─────────────────────────────────────────────────────────────
  return (
    <aside data-tour="node-panel" className="relative w-56 bg-page-bg border-r border-[var(--color-border-default)] overflow-y-auto flex-shrink-0 transition-all duration-200">
      <div className="px-4 pt-4 pb-3 flex items-center justify-between">
        <p className="text-[10px] font-semibold text-[var(--color-text-muted)] uppercase tracking-widest">{t('components')}</p>
        <button
          onClick={onToggle}
          aria-label="Collapse panel"
          className="w-5 h-5 rounded flex items-center justify-center text-[var(--color-text-muted)] hover:text-[var(--color-text-secondary)] transition-colors"
        >
          <svg width="10" height="10" viewBox="0 0 12 12" fill="none">
            <path d="M8 2L4 6l4 4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
          </svg>
        </button>
      </div>

      <div className="px-3 pb-3">
        <div className="h-9 rounded-xl border border-[var(--color-border-subtle)] bg-[#ffffff]/70 dark:bg-[#1C1C1E]/70 flex items-center gap-2 px-3">
          <svg className="w-3.5 h-3.5 text-[var(--color-text-muted)]" fill="none" stroke="currentColor" strokeWidth={1.8} viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-4.35-4.35M10.5 18a7.5 7.5 0 110-15 7.5 7.5 0 010 15z" />
          </svg>
          <input
            value={query}
            onChange={(event) => {
              setQuery(event.target.value)
            }}
            placeholder={lang === 'tr' ? 'Node ara...' : 'Search nodes...'}
            className="min-w-0 flex-1 bg-transparent outline-none text-[12px] text-[var(--color-text-primary)] placeholder:text-[var(--color-text-muted)]"
          />
        </div>
      </div>

      {!activeCategory && !queryActive && (
        <div className="px-3 pb-4 space-y-2">
          <p className="px-1 pb-1 text-[10px] uppercase tracking-[0.14em] font-semibold text-[var(--color-text-muted)]">
            {lang === 'tr' ? 'Kategori seç' : 'Choose category'}
          </p>
          {CATEGORIES.map(({ key, labelKey, accent, dot }) => {
            const defs = NODE_DEFINITIONS.filter((d) => d.category === key)
            return (
              <button
                key={key}
                type="button"
                draggable
                onDragStart={(e) => onCategoryDragStart(e, key)}
                onClick={() => chooseCategory(key)}
                className="w-full min-h-[58px] rounded-xl px-3 py-2.5 text-left transition-colors flex items-center gap-3 hover:bg-primary/[0.08] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary/30"
              >
                <span className={`w-3 h-3 rounded-full ${dot} flex-shrink-0`} />
                <span className="min-w-0 flex-1">
                  <span className={`block text-[11px] font-semibold uppercase tracking-[0.12em] ${accent}`}>{t(labelKey)}</span>
                  <span className="mt-1 block text-[11px] text-[var(--color-text-muted)]">
                    {defs.length} {lang === 'tr' ? 'node seçeneği' : 'node options'}
                  </span>
                </span>
                <svg width="12" height="12" viewBox="0 0 12 12" fill="none" className="text-[var(--color-text-muted)] flex-shrink-0" aria-hidden="true">
                  <path d="M4 2l4 4-4 4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
                </svg>
              </button>
            )
          })}
        </div>
      )}

      {(activeCategory || queryActive) && (
        <div className="px-3 pb-4">
          <div className="mb-3 flex items-center gap-2">
            {!queryActive && (
              <button
                type="button"
                onClick={() => setSelectedCategory(null)}
                className="w-7 h-7 rounded-lg flex items-center justify-center text-[var(--color-text-muted)] hover:text-[var(--color-text-primary)] hover:bg-[var(--color-secondary)] transition-colors"
                aria-label={lang === 'tr' ? 'Kategorilere dön' : 'Back to categories'}
              >
                <svg width="11" height="11" viewBox="0 0 12 12" fill="none">
                  <path d="M8 2L4 6l4 4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
                </svg>
              </button>
            )}
            <div className="min-w-0 flex-1">
              <p className="text-[10px] uppercase tracking-[0.14em] font-semibold text-[var(--color-text-muted)]">
                {queryActive ? (lang === 'tr' ? 'Arama sonuçları' : 'Search results') : (lang === 'tr' ? 'Node seçenekleri' : 'Node options')}
              </p>
              <p className={`mt-0.5 text-[12px] font-semibold truncate ${activeCategoryMeta?.accent ?? 'text-[var(--color-text-primary)]'}`}>
                {queryActive ? `${activeDefinitions.length} ${lang === 'tr' ? 'sonuç' : 'results'}` : activeCategoryMeta ? t(activeCategoryMeta.labelKey) : ''}
              </p>
            </div>
          </div>

          <div className="space-y-1.5">
            {activeDefinitions.map((def) => (
              <div
                key={def.type}
                onMouseEnter={() => setHovered(def)}
                onMouseLeave={() => setHovered(null)}
                className="px-3 py-2.5 rounded-xl hover:bg-primary/[0.08] flex items-center gap-3 transition-colors"
              >
                <span className={`w-6 h-6 rounded-md flex items-center justify-center text-[11px] font-semibold text-white flex-shrink-0 ${CATEGORY_ICON_BG[def.category] ?? 'bg-[var(--color-secondary)]'}`}>
                  {def.icon}
                </span>
                <div className="min-w-0">
                  <div className="text-[12px] font-medium text-[var(--color-text-primary)] leading-tight truncate">{nodeLabel(def, t)}</div>
                  <div className="text-[10px] text-[var(--color-text-muted)] leading-tight truncate mt-0.5">{nodeDescription(def, t)}</div>
                </div>
              </div>
            ))}
            {activeDefinitions.length === 0 && (
              <div className="rounded-xl bg-[var(--color-secondary)] px-3 py-4 text-[12px] text-[var(--color-text-muted)] text-center">
                {lang === 'tr' ? 'Node bulunamadı.' : 'No nodes found.'}
              </div>
            )}
          </div>
        </div>
      )}
      {hovered && <NodeHoverPreview def={hovered} t={t} lang={lang as DashboardLang} />}
    </aside>
  )
}

function nodeLabel(def: NodeDefinition, t: (key: TranslationKey) => string) {
  return def.labelKey ? t(def.labelKey) : def.label
}

function nodeDescription(def: NodeDefinition, t: (key: TranslationKey) => string) {
  return def.descKey ? t(def.descKey) : def.description
}

function NodeHoverPreview({ def, t, lang }: { def: NodeDefinition; t: (key: TranslationKey) => string; lang: DashboardLang }) {
  const isChart = def.category === 'visualization'

  return (
    <div className="fixed left-[244px] top-[72px] z-[90] w-[390px] rounded-2xl border border-[var(--color-border-default)] bg-[#ffffff] dark:bg-[#1C1C1E] shadow-2xl overflow-hidden pointer-events-none">
      <div className="p-4 border-b border-[var(--color-border-subtle)]">
        <div className="flex items-start gap-3">
          <span className={`w-9 h-9 rounded-xl flex items-center justify-center text-[12px] font-semibold text-white ${CATEGORY_ICON_BG[def.category] ?? 'bg-[#8E8E93]'}`}>{def.icon}</span>
          <div className="min-w-0">
            <p className="text-[14px] font-semibold text-[var(--color-text-primary)] truncate">{nodeLabel(def, t)}</p>
            <p className="mt-1 text-[11px] leading-relaxed text-[var(--color-text-secondary)]">{nodeDescription(def, t)}</p>
          </div>
        </div>
      </div>
      <div className={isChart ? 'p-4' : 'p-4'}>
        {isChart ? <ChartMiniPreview type={def.type} lang={lang} /> : <TextPreview def={def} />}
      </div>
    </div>
  )
}

function TextPreview({ def }: { def: NodeDefinition }) {
  const input = def.category === 'source' ? 'None' : def.category === 'output' ? 'Workflow outputs' : 'DataFrame / upstream result'
  const output = def.category === 'output' ? 'Dashboard or report' : def.category === 'visualization' ? 'Chart panel' : 'DataFrame + summary'
  return (
    <div className="space-y-2">
      <PreviewRow label="Input" value={input} />
      <PreviewRow label="Output" value={output} />
      <div className="rounded-xl bg-[var(--color-secondary)] p-3 text-[11px] leading-relaxed text-[var(--color-text-secondary)]">
        {Object.keys(def.defaultConfig).length ? `Config: ${Object.keys(def.defaultConfig).slice(0, 5).join(', ')}` : 'No setup required before connecting this node.'}
      </div>
    </div>
  )
}

function PreviewRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between gap-3 rounded-xl bg-[var(--color-secondary)] px-3 py-2">
      <span className="text-[10px] uppercase tracking-[0.12em] text-[var(--color-text-muted)]">{label}</span>
      <span className="text-[11px] text-[var(--color-text-secondary)] truncate">{value}</span>
    </div>
  )
}

function ChartMiniPreview({ type, lang }: { type: string; lang: DashboardLang }) {
  const definition = CHART_DEFINITIONS.find((chart) => chart.type === type)
  return (
    <div className="space-y-3">
      <div className="h-[230px] rounded-2xl border border-[var(--color-border-subtle)] bg-page-bg p-3 overflow-hidden">
        <div className="h-full w-full rounded-xl bg-[var(--color-bg-page)]">
          <ChartNodePreview type={type} language={lang === 'tr' ? 'tr' : 'en'} />
        </div>
      </div>
      <div className="grid grid-cols-2 gap-2">
        <PreviewRow label={lang === 'tr' ? 'Tür' : 'Family'} value={definition?.family ?? 'Chart'} />
        <PreviewRow label={lang === 'tr' ? 'Girdi' : 'Input'} value={definition?.input?.replace(/_/g, ' ') ?? 'Data'} />
      </div>
    </div>
  )
}
