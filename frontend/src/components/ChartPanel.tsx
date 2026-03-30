import { useEffect, useRef, useState } from 'react';
import { motion } from 'framer-motion';
import {
  BarChart3,
  LineChart,
  PieChart,
  ScatterChart,
  Sparkles,
  RefreshCw,
} from 'lucide-react';
import embed from 'vega-embed';
import type { ChartRecommendation, ChartResponse } from '../types';

interface ChartPanelProps {
  recommendations: ChartRecommendation[];
  onSelectChart: (rec: ChartRecommendation) => Promise<void>;
  currentChart: ChartResponse | null;
  selectedRecommendation: ChartRecommendation | null;
  isLoading: boolean;
}

const chartIcons: Record<string, React.ComponentType<{ className?: string }>> = {
  histogram: BarChart3,
  bar_chart: BarChart3,
  bar_chart_aggregated: BarChart3,
  line_chart: LineChart,
  line_chart_multi: LineChart,
  scatter: ScatterChart,
  scatter_colored: ScatterChart,
  area_chart: LineChart,
  boxplot: BarChart3,
  heatmap: PieChart,
};

export function ChartPanel({
  recommendations,
  onSelectChart,
  currentChart,
  selectedRecommendation,
  isLoading,
}: ChartPanelProps) {
  const chartRef = useRef<HTMLDivElement>(null);
  const [chartError, setChartError] = useState<string | null>(null);

  useEffect(() => {
    if (!currentChart || !chartRef.current) return;

    let view: { finalize?: () => void } | null = null;
    let cancelled = false;

    setChartError(null);

    const renderChart = async () => {
      try {
        if (!chartRef.current) return;

        chartRef.current.innerHTML = '';

        const spec = {
          ...currentChart.chart_spec,
          width: 700,
          height: 400,
          autosize: {
            type: 'fit',
            contains: 'padding',
          },
          background: 'transparent',
          config: {
            ...(typeof currentChart.chart_spec.config === 'object' &&
            currentChart.chart_spec.config !== null
              ? currentChart.chart_spec.config
              : {}),
            view: { stroke: 'transparent' },
            axis: {
              domainColor: '#415a77',
              gridColor: 'rgba(119, 141, 169, 0.15)',
              tickColor: '#415a77',
              labelColor: '#778da9',
              titleColor: '#e0e1dd',
            },
            legend: {
              labelColor: '#778da9',
              titleColor: '#e0e1dd',
            },
            title: {
              color: '#e0e1dd',
            },
          },
        };

        await new Promise((resolve) => setTimeout(resolve, 0));
        if (cancelled || !chartRef.current) return;

        const result = await embed(chartRef.current, spec as any, {
          actions: false,
          renderer: 'svg',
        });

        if (cancelled) {
          result.view.finalize();
          return;
        }

        view = result.view;
      } catch (err) {
        console.error('Chart render error:', err);
        if (!cancelled) {
          setChartError('Failed to render chart');
        }
      }
    };

    renderChart();

    return () => {
      cancelled = true;
      if (view?.finalize) {
        view.finalize();
      }
      if (chartRef.current) {
        chartRef.current.innerHTML = '';
      }
    };
  }, [currentChart, selectedRecommendation]);

  return (
    <div className="space-y-6">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="glass-card p-6"
      >
        <h3 className="text-lg font-display font-semibold mb-4 flex items-center gap-2">
          <Sparkles className="w-5 h-5 text-gold" />
          Recommended Charts
        </h3>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {recommendations.map((rec, index) => {
            const Icon = chartIcons[rec.chart_type] || BarChart3;
            const isSelected = selectedRecommendation?.title === rec.title;

            return (
              <motion.button
                key={`${rec.title}-${index}`}
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: index * 0.05 }}
                onClick={() => onSelectChart(rec)}
                disabled={isLoading}
                className={`
                  p-4 rounded-xl text-left transition-all duration-200
                  ${
                    isSelected
                      ? 'bg-teal/20 border-2 border-teal shadow-glow'
                      : 'bg-navy/50 border border-steel/20 hover:border-steel/40 hover:bg-navy'
                  }
                  ${isLoading ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}
                `}
              >
                <div className="flex items-start gap-3">
                  <div
                    className={`p-2 rounded-lg ${
                      isSelected ? 'bg-teal/20' : 'bg-slate/20'
                    }`}
                  >
                    <Icon className={`w-5 h-5 ${isSelected ? 'text-teal' : 'text-steel'}`} />
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className={`font-medium truncate ${isSelected ? 'text-teal' : 'text-silver'}`}>
                      {rec.title}
                    </p>
                    <p className="text-sm text-steel mt-1 font-mono">
                      {rec.chart_type.replace(/_/g, ' ')}
                    </p>
                  </div>
                </div>
              </motion.button>
            );
          })}
        </div>
      </motion.div>

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
        className="glass-card overflow-hidden"
      >
        <div className="p-4 border-b border-steel/20 flex items-center justify-between">
          <h3 className="text-lg font-display font-semibold flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-teal"></span>
            Visualization
          </h3>
          {selectedRecommendation && (
            <button
              onClick={() => onSelectChart(selectedRecommendation)}
              disabled={isLoading}
              className="p-2 rounded-lg hover:bg-navy transition-colors disabled:opacity-50"
            >
              <RefreshCw className={`w-4 h-4 text-steel ${isLoading ? 'animate-spin' : ''}`} />
            </button>
          )}
        </div>

        <div className="p-6 min-h-[450px]">
          <div className="relative min-h-[390px]">
            {chartError ? (
              <div className="h-[390px] flex items-center justify-center text-coral text-center">
                <p>{chartError}</p>
              </div>
            ) : currentChart ? (
              <motion.div
                key={selectedRecommendation?.title || 'chart'}
                initial={{ opacity: 0.9, scale: 0.98 }}
                animate={{ opacity: 1, scale: 1 }}
                className="w-full"
              >
                <div ref={chartRef} className="w-full min-h-[390px] overflow-x-auto" />
              </motion.div>
            ) : (
              <div className="h-[390px] flex flex-col items-center justify-center text-center text-steel">
                <BarChart3 className="w-16 h-16 mx-auto mb-4 opacity-30" />
                <p>Select a recommended chart to visualize your data</p>
              </div>
            )}

            {isLoading && (
              <div className="absolute inset-0 bg-midnight/35 backdrop-blur-[1px] flex flex-col items-center justify-center gap-4 rounded-lg">
                <div className="w-12 h-12 rounded-full border-2 border-teal border-t-transparent animate-spin" />
                <p className="text-steel">Updating chart...</p>
              </div>
            )}
          </div>
        </div>

        {currentChart && currentChart.stats && (
          <div className="px-6 pb-6">
            <div className="p-4 bg-navy/50 rounded-xl">
              <h4 className="text-sm font-semibold text-steel mb-3">Summary Statistics</h4>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                {Object.entries(currentChart.stats).map(([col, stats]) => (
                  <div key={col} className="space-y-1">
                    <p className="text-xs text-teal font-mono">{col}</p>
                    {Object.entries(stats).slice(0, 4).map(([key, value]) => (
                      <p key={key} className="text-xs text-steel">
                        <span className="opacity-60">{key}:</span>{' '}
                        <span className="font-mono">
                          {typeof value === 'number'
                            ? value.toLocaleString(undefined, { maximumFractionDigits: 2 })
                            : String(value)}
                        </span>
                      </p>
                    ))}
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </motion.div>
    </div>
  );
}