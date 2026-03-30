import { motion } from 'framer-motion';
import { Table, Database, FileText, AlertTriangle } from 'lucide-react';
import type { UploadResponse, ProfileResponse } from '../types';

interface DataPreviewProps {
  uploadData: UploadResponse;
  profile: ProfileResponse | null;
  isLoadingProfile: boolean;
}

export function DataPreview({ uploadData, profile, isLoadingProfile }: DataPreviewProps) {
  const { metadata, preview } = uploadData;

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, delay: 0.1 }}
      className="space-y-6"
    >
      {/* Quick Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { label: 'Rows', value: metadata.rows.toLocaleString(), icon: Database, color: 'teal' },
          { label: 'Columns', value: metadata.columns, icon: Table, color: 'violet' },
          { label: 'Memory', value: `${metadata.memory_usage_mb} MB`, icon: FileText, color: 'gold' },
          { 
            label: 'Quality', 
            value: profile ? `${profile.quality_score.overall}%` : '...', 
            icon: AlertTriangle, 
            color: profile && profile.quality_score.overall >= 80 ? 'teal' : 'coral' 
          },
        ].map((stat, index) => (
          <motion.div
            key={stat.label}
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: index * 0.1 }}
            className="glass-card p-4"
          >
            <div className="flex items-center gap-3">
              <div className={`p-2 rounded-lg bg-${stat.color}/10`}>
                <stat.icon className={`w-5 h-5 text-${stat.color}`} />
              </div>
              <div>
                <p className="text-steel text-sm">{stat.label}</p>
                <p className="text-xl font-display font-semibold">{stat.value}</p>
              </div>
            </div>
          </motion.div>
        ))}
      </div>

      {/* Data Quality Score */}
      {profile && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.3 }}
          className="glass-card p-6"
        >
          <h3 className="text-lg font-display font-semibold mb-4 flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-teal"></span>
            Data Quality
          </h3>
          <div className="grid grid-cols-3 gap-6">
            {[
              { name: 'Completeness', value: profile.quality_score.completeness },
              { name: 'Uniqueness', value: profile.quality_score.uniqueness },
              { name: 'Validity', value: profile.quality_score.validity },
            ].map((metric) => (
              <div key={metric.name}>
                <div className="flex justify-between text-sm mb-2">
                  <span className="text-steel">{metric.name}</span>
                  <span className="font-mono">{metric.value}%</span>
                </div>
                <div className="h-2 bg-navy rounded-full overflow-hidden">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${metric.value}%` }}
                    transition={{ duration: 0.8, delay: 0.5 }}
                    className={`h-full rounded-full ${
                      metric.value >= 80 ? 'bg-teal' : metric.value >= 50 ? 'bg-gold' : 'bg-coral'
                    }`}
                  />
                </div>
              </div>
            ))}
          </div>
        </motion.div>
      )}

      {/* Column Types */}
      {profile && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.4 }}
          className="glass-card p-6"
        >
          <h3 className="text-lg font-display font-semibold mb-4 flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-violet"></span>
            Column Types
          </h3>
          <div className="flex flex-wrap gap-2">
            {Object.entries(profile.column_types).map(([col, type]) => (
              <span
                key={col}
                className={`
                  px-3 py-1.5 rounded-lg text-sm font-mono
                  ${type === 'numeric' ? 'bg-teal/10 text-teal border border-teal/30' : ''}
                  ${type === 'categorical' ? 'bg-violet/10 text-violet border border-violet/30' : ''}
                  ${type === 'temporal' ? 'bg-gold/10 text-gold border border-gold/30' : ''}
                  ${type === 'text' ? 'bg-steel/10 text-steel border border-steel/30' : ''}
                  ${type === 'boolean' ? 'bg-coral/10 text-coral border border-coral/30' : ''}
                  ${type === 'identifier' ? 'bg-navy text-steel border border-steel/30' : ''}
                `}
              >
                {col}
                <span className="ml-2 opacity-60">{type}</span>
              </span>
            ))}
          </div>
        </motion.div>
      )}

      {/* Recommendations */}
      {profile && profile.recommendations.length > 0 && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.5 }}
          className="glass-card p-6"
        >
          <h3 className="text-lg font-display font-semibold mb-4 flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-gold"></span>
            Recommendations
          </h3>
          <ul className="space-y-2">
            {profile.recommendations.map((rec, i) => (
              <li key={i} className="flex items-start gap-3 text-steel">
                <span className="text-gold mt-1">→</span>
                <span>{rec}</span>
              </li>
            ))}
          </ul>
        </motion.div>
      )}

      {/* Data Table Preview */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.6 }}
        className="glass-card overflow-hidden"
      >
        <div className="p-4 border-b border-steel/20">
          <h3 className="text-lg font-display font-semibold flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-coral"></span>
            Data Preview
            <span className="text-sm font-normal text-steel ml-2">
              (showing {preview.preview_rows} of {preview.total_rows} rows)
            </span>
          </h3>
        </div>
        <div className="overflow-x-auto max-h-96">
          <table className="data-table">
            <thead>
              <tr>
                {preview.columns.map((col) => (
                  <th key={col}>{col}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {preview.data.map((row, i) => (
                <tr key={i}>
                  {preview.columns.map((col) => (
                    <td key={col}>
                      {row[col] !== null && row[col] !== undefined 
                        ? String(row[col]) 
                        : <span className="text-coral/50 italic">null</span>
                      }
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </motion.div>

      {/* Loading state for profile */}
      {isLoadingProfile && (
        <div className="glass-card p-6">
          <div className="flex items-center gap-4">
            <div className="w-8 h-8 rounded-full border-2 border-teal border-t-transparent animate-spin" />
            <span className="text-steel">Analyzing your data...</span>
          </div>
        </div>
      )}
    </motion.div>
  );
}
