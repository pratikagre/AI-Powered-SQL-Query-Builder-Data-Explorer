import React, { useState } from "react";
import { History, Star, Play, Edit, Trash2, Clock, Calendar, CheckCircle2, XCircle } from "lucide-react";

export default function QueryHistory({ 
  history = [], 
  savedQueries = [], 
  onSelectQuery,
  onDeleteSaved 
}) {
  const [activeTab, setActiveTab] = useState("history"); // "history" or "favorites"

  const formatTime = (timeStr) => {
    try {
      // Just extract the time part for compactness
      if (!timeStr) return "";
      const parts = timeStr.split(" ");
      return parts.length > 1 ? parts[1] : timeStr;
    } catch (e) {
      return timeStr;
    }
  };

  return (
    <div className="flex flex-col h-full glass-panel border border-slate-800 rounded-xl overflow-hidden shadow-xl">
      {/* Tabs Header */}
      <div className="flex border-b border-slate-800 bg-slate-900/40">
        <button
          onClick={() => setActiveTab("history")}
          className={`flex-1 flex items-center justify-center gap-1.5 py-3 text-xs font-semibold border-b-2 transition-all ${
            activeTab === "history"
              ? "border-zinc-400 text-zinc-300 bg-zinc-800/10"
              : "border-transparent text-slate-500 hover:text-slate-350"
          }`}
        >
          <History className="w-3.5 h-3.5" />
          <span>History</span>
        </button>
        <button
          onClick={() => setActiveTab("favorites")}
          className={`flex-1 flex items-center justify-center gap-1.5 py-3 text-xs font-semibold border-b-2 transition-all ${
            activeTab === "favorites"
              ? "border-zinc-400 text-zinc-300 bg-zinc-800/10"
              : "border-transparent text-slate-500 hover:text-slate-350"
          }`}
        >
          <Star className="w-3.5 h-3.5" />
          <span>Saved Favorites</span>
        </button>
      </div>

      {/* Tabs Content */}
      <div className="flex-1 overflow-y-auto p-3 space-y-2">
        {activeTab === "history" ? (
          history.length === 0 ? (
            <div className="text-center py-8 text-xs text-slate-500">
              No recent queries. Generate and execute a query to see it in history.
            </div>
          ) : (
            history.map((item) => (
              <div 
                key={item.id} 
                className="p-3 bg-slate-950/20 border border-slate-900 rounded-lg hover:border-slate-850 hover:bg-slate-950/40 transition-all flex flex-col gap-2 group"
              >
                {/* Header: Prompt and Status */}
                <div className="flex items-start justify-between gap-2">
                  <div className="text-xs font-medium text-slate-300 leading-snug line-clamp-2">
                    {item.prompt}
                  </div>
                  <div className="shrink-0 pt-0.5">
                    {item.status === "success" ? (
                      <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" title="Success" />
                    ) : (
                      <XCircle className="w-3.5 h-3.5 text-rose-400" title={item.error || "Failed"} />
                    )}
                  </div>
                </div>

                {/* SQL Code Block preview */}
                <pre className="p-2 bg-slate-950 rounded font-mono text-[10px] text-zinc-300/90 overflow-x-auto whitespace-pre-wrap max-h-16 border border-slate-900 leading-normal">
                  {item.sql_query}
                </pre>

                {/* Footer Metadata & Actions */}
                <div className="flex items-center justify-between text-[9.5px] text-slate-500">
                  <div className="flex items-center gap-2">
                    <span className="flex items-center gap-0.5">
                      <Clock className="w-3 h-3" />
                      {item.execution_time_ms}ms
                    </span>
                    <span className="flex items-center gap-0.5">
                      <Calendar className="w-3 h-3" />
                      {formatTime(item.created_at)}
                    </span>
                  </div>
                  
                  {/* Actions */}
                  <button
                    onClick={() => onSelectQuery(item.prompt, item.sql_query)}
                    className="opacity-0 group-hover:opacity-100 flex items-center gap-0.5 px-2 py-0.5 bg-zinc-800 hover:bg-zinc-700 border border-zinc-700 text-zinc-300 rounded transition-all"
                  >
                    <Play className="w-2.5 h-2.5 fill-current" />
                    <span>Run</span>
                  </button>
                </div>
              </div>
            ))
          )
        ) : (
          savedQueries.length === 0 ? (
            <div className="text-center py-8 text-xs text-slate-500">
              No bookmarked queries. Click "Save" on the SQL editor to add queries here.
            </div>
          ) : (
            savedQueries.map((item) => (
              <div 
                key={item.id} 
                className="p-3 bg-slate-950/20 border border-slate-900 rounded-lg hover:border-slate-850 hover:bg-slate-950/40 transition-all flex flex-col gap-2 group"
              >
                {/* Header: Name and Trash Icon */}
                <div className="flex items-center justify-between gap-2">
                  <div className="text-xs font-semibold text-zinc-200 truncate">
                    {item.name}
                  </div>
                  <button
                    onClick={() => onDeleteSaved(item.id)}
                    className="p-1 text-slate-500 hover:text-rose-400 hover:bg-rose-500/10 rounded transition-colors"
                    title="Delete favorite"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>

                {/* Prompt associated */}
                <div className="text-[11px] text-slate-400 leading-snug italic">
                  "{item.prompt}"
                </div>

                {/* SQL Code Block preview */}
                <pre className="p-2 bg-slate-950 rounded font-mono text-[10px] text-zinc-300/90 overflow-x-auto whitespace-pre-wrap max-h-16 border border-slate-900 leading-normal">
                  {item.sql_query}
                </pre>

                {/* Footer Metadata & Actions */}
                <div className="flex items-center justify-between text-[9.5px] text-slate-500">
                  <span className="flex items-center gap-0.5">
                    <Calendar className="w-3 h-3" />
                    {formatTime(item.created_at)}
                  </span>
                  
                  {/* Actions */}
                  <button
                    onClick={() => onSelectQuery(item.prompt, item.sql_query)}
                    className="flex items-center gap-0.5 px-2 py-0.5 bg-zinc-850 hover:bg-zinc-800 border border-zinc-700 text-zinc-350 rounded transition-all"
                  >
                    <Edit className="w-2.5 h-2.5" />
                    <span>Load</span>
                  </button>
                </div>
              </div>
            ))
          )
        )}
      </div>
    </div>
  );
}
