import { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { motion, AnimatePresence } from 'framer-motion';
import { Upload, FileSpreadsheet, AlertCircle, CheckCircle2 } from 'lucide-react';

interface FileUploadProps {
  onUpload: (file: File) => Promise<void>;
  isLoading: boolean;
}

export function FileUpload({ onUpload, isLoading }: FileUploadProps) {
  const [error, setError] = useState<string | null>(null);
  const [uploadedFile, setUploadedFile] = useState<string | null>(null);

  const onDrop = useCallback(
    async (acceptedFiles: File[]) => {
      setError(null);
      const file = acceptedFiles[0];
      
      if (!file) return;

      // Validate file type
      const validTypes = ['.csv', '.parquet', '.pq', '.xlsx', '.xls', '.json'];
      const fileExt = '.' + file.name.split('.').pop()?.toLowerCase();
      
      if (!validTypes.includes(fileExt)) {
        setError('Please upload a CSV, Parquet, Excel, or JSON file');
        return;
      }

      // Validate file size (100MB max)
      if (file.size > 100 * 1024 * 1024) {
        setError('File size must be less than 100MB');
        return;
      }

      try {
        setUploadedFile(file.name);
        await onUpload(file);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Upload failed');
        setUploadedFile(null);
      }
    },
    [onUpload]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'text/csv': ['.csv'],
      'application/vnd.apache.parquet': ['.parquet', '.pq'],
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'],
      'application/vnd.ms-excel': ['.xls'],
      'application/json': ['.json'],
    },
    maxFiles: 1,
    disabled: isLoading,
  });

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
      className="w-full max-w-2xl mx-auto"
    >
      <div
        {...getRootProps()}
        className={`
          relative p-12 rounded-2xl cursor-pointer transition-all duration-300
          ${isDragActive 
            ? 'bg-teal/10 border-2 border-teal shadow-glow' 
            : 'glass-card border-2 border-transparent hover:border-steel/30'
          }
          ${isLoading ? 'pointer-events-none opacity-70' : ''}
        `}
      >
        <input {...getInputProps()} />
        
        <div className="flex flex-col items-center text-center">
          <motion.div
            animate={isDragActive ? { scale: 1.1, y: -5 } : { scale: 1, y: 0 }}
            transition={{ type: 'spring', stiffness: 300 }}
            className={`
              w-20 h-20 rounded-2xl flex items-center justify-center mb-6
              ${isDragActive ? 'bg-teal/20' : 'bg-navy'}
            `}
          >
            {isLoading ? (
              <motion.div
                animate={{ rotate: 360 }}
                transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
              >
                <FileSpreadsheet className="w-10 h-10 text-teal" />
              </motion.div>
            ) : (
              <Upload className={`w-10 h-10 ${isDragActive ? 'text-teal' : 'text-steel'}`} />
            )}
          </motion.div>

          <h3 className="text-xl font-display font-semibold mb-2">
            {isLoading ? 'Processing your data...' : 'Drop your dataset here'}
          </h3>
          
          <p className="text-steel mb-4">
            {isDragActive
              ? 'Release to upload'
              : 'or click to browse files'
            }
          </p>

          <div className="flex flex-wrap gap-2 justify-center">
            {['CSV', 'Parquet', 'Excel', 'JSON'].map((type) => (
              <span
                key={type}
                className="px-3 py-1 text-xs font-mono bg-navy rounded-full text-steel"
              >
                {type}
              </span>
            ))}
          </div>
        </div>

        {/* Animated border on drag */}
        <AnimatePresence>
          {isDragActive && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="absolute inset-0 rounded-2xl pointer-events-none"
              style={{
                background: 'linear-gradient(135deg, rgba(78, 205, 196, 0.1), rgba(108, 92, 231, 0.1))',
              }}
            />
          )}
        </AnimatePresence>
      </div>

      {/* Status messages */}
      <AnimatePresence mode="wait">
        {error && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="mt-4 p-4 rounded-xl bg-coral/10 border border-coral/30 flex items-center gap-3"
          >
            <AlertCircle className="w-5 h-5 text-coral flex-shrink-0" />
            <span className="text-coral">{error}</span>
          </motion.div>
        )}

        {uploadedFile && !error && !isLoading && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="mt-4 p-4 rounded-xl bg-teal/10 border border-teal/30 flex items-center gap-3"
          >
            <CheckCircle2 className="w-5 h-5 text-teal flex-shrink-0" />
            <span className="text-teal">Uploaded: {uploadedFile}</span>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}
