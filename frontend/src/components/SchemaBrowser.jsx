import React, { useState, useRef } from "react";
import { Database, ChevronDown, ChevronRight, Upload, AlertCircle, CheckCircle, Loader2 } from "lucide-react";

export default function SchemaBrowser({ tables = [], onUploadSuccess, backendUrl }) {
  const [expandedTables, setExpandedTables] = useState({});
  const [uploading, setUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState(null); // { type: 'success'|'error', message: '' }
  const fileInputRef = useRef(null);

  const toggleTable = (tableName) => {
    setExpandedTables(prev => ({
      ...prev,
      [tableName]: !prev[tableName]
    }));
  };

  const handleUploadClick = () => {
    fileInputRef.current?.click();
  };

  const handleFileChange = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setUploading(true);
    setUploadStatus(null);

    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch(`${backendUrl}/api/schema/upload`, {
        method: "POST",
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Failed to upload schema file.");
      }

      setUploadStatus({
        type: "success",
        message: data.message || "Schema loaded successfully!"
      });

      if (onUploadSuccess) {
        onUploadSuccess();
      }
      
      // Auto-hide success message after 5 seconds
      setTimeout(() => setUploadStatus(null), 5000);

    } catch (err) {
      setUploadStatus({
        type: "error",
        message: err.message || "Network error. Failed to connect to server."
      });
    } finally {
      setUploading(false);
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    }
  };

  return (
    <div className="flex flex-col h-full glass-panel border border-slate-800 rounded-xl overflow-hidden shadow-xl">
      {/* Header */}
      <div className="p-4 border-b border-slate-800 bg-slate-900/50 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Database className="w-5 h-5 text-zinc-400" />
          <span className="font-semibold text-slate-200">Schema Explorer</span>
        </div>
        <button
          onClick={handleUploadClick}
          disabled={uploading}
          className="flex items-center gap-1.5 px-2.5 py-1.5 text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-md border border-slate-700 transition-colors disabled:opacity-50"
          title="Upload DDL (.sql) or JSON schema"
        >
          {uploading ? (
            <Loader2 className="w-3.5 h-3.5 animate-spin text-zinc-400" />
          ) : (
            <Upload className="w-3.5 h-3.5" />
          )}
          Upload
        </button>
        <input
          type="file"
          ref={fileInputRef}
          onChange={handleFileChange}
          accept=".sql,.json"
          className="hidden"
        />
      </div>

      {/* Upload Messages */}
      {uploadStatus && (
        <div className={`p-3 border-b text-xs flex items-start gap-2 ${
          uploadStatus.type === "success" 
            ? "bg-emerald-950/30 text-emerald-300 border-emerald-900/50" 
            : "bg-rose-950/30 text-rose-300 border-rose-900/50"
        }`}>
          {uploadStatus.type === "success" ? (
            <CheckCircle className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
          ) : (
            <AlertCircle className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
          )}
          <span className="leading-relaxed">{uploadStatus.message}</span>
        </div>
      )}

      {/* Tables & Columns tree list */}
      <div className="flex-1 overflow-y-auto p-3 space-y-1">
        {tables.length === 0 ? (
          <div className="text-center py-8 px-4 text-xs text-slate-500">
            No tables loaded. Upload a DDL schema file (.sql) or describe tables using JSON.
          </div>
        ) : (
          tables.map((table) => {
            const isExpanded = expandedTables[table.name];
            return (
              <div key={table.name} className="border border-slate-900 rounded-lg overflow-hidden bg-slate-950/20">
                <button
                  onClick={() => toggleTable(table.name)}
                  className="w-full flex items-center justify-between p-2.5 text-left text-xs font-semibold text-slate-300 hover:text-white hover:bg-slate-800/40 transition-colors"
                >
                  <div className="flex items-center gap-2">
                    <Database className="w-3.5 h-3.5 text-zinc-500" />
                    <span>{table.name}</span>
                    <span className="text-[10px] text-slate-500 font-normal">
                      ({table.columns?.length || 0})
                    </span>
                  </div>
                  {isExpanded ? (
                    <ChevronDown className="w-3.5 h-3.5 text-slate-500" />
                  ) : (
                    <ChevronRight className="w-3.5 h-3.5 text-slate-500" />
                  )}
                </button>

                {isExpanded && (
                  <div className="pl-6 pr-2 pb-2 bg-slate-950/30 border-t border-slate-900 divide-y divide-slate-900/50 text-[11px] text-slate-400">
                    {table.columns?.map((col) => (
                      <div key={col.name} className="py-1.5 flex items-center justify-between">
                        <span className={`font-mono ${col.primary_key ? "text-amber-400 font-semibold" : "text-slate-300"}`}>
                          {col.name}
                          {col.primary_key && " 🔑"}
                        </span>
                        <span className="text-[10px] text-slate-500 font-mono">
                          {col.type?.toUpperCase()}
                        </span>
                      </div>
                    ))}
                    {table.foreign_keys && table.foreign_keys.length > 0 && (
                      <div className="pt-2 mt-1 border-t border-dashed border-slate-900">
                        <div className="text-[9px] uppercase tracking-wider text-slate-500 font-bold mb-1">Foreign Keys</div>
                        {table.foreign_keys.map((fk, idx) => (
                          <div key={idx} className="text-[9.5px] leading-tight text-slate-500 font-mono">
                            {fk.column} ➔ {fk.ref_table}({fk.ref_column})
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
