import React, { useState } from "react";
import { Play, Bookmark, Code, ShieldCheck, RefreshCw, XCircle, Check, Loader2 } from "lucide-react";

export default function SQLEditor({ 
  sql, 
  setSql, 
  onExecute, 
  executing, 
  onSave, 
  originalPrompt,
  validationError 
}) {
  const [saveModalOpen, setSaveModalOpen] = useState(false);
  const [favoriteName, setFavoriteName] = useState("");

  const handleExecute = () => {
    if (!sql.trim() || executing) return;
    onExecute();
  };

  const handleSaveSubmit = (e) => {
    e.preventDefault();
    if (!favoriteName.trim()) return;
    onSave(favoriteName.trim());
    setFavoriteName("");
    setSaveModalOpen(false);
  };

  return (
    <div className="glass-panel border border-slate-800 rounded-xl overflow-hidden shadow-xl flex flex-col h-[320px]">
      {/* Editor Tab Bar */}
      <div className="px-4 py-3 bg-slate-900/50 border-b border-slate-800 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Code className="w-4 h-4 text-zinc-400" />
          <span className="text-xs font-semibold text-slate-300">Generated SQL Editor</span>
          {sql && (
            <div className="flex items-center gap-1.5 px-2 py-0.5 bg-zinc-800 border border-zinc-700 text-[10px] text-zinc-300 rounded-full font-medium">
              <ShieldCheck className="w-3 h-3 text-zinc-400" />
              <span>SELECT Only Sandbox</span>
            </div>
          )}
        </div>

        {/* Quick Actions */}
        <div className="flex items-center gap-2">
          {sql && (
            <button
              onClick={() => setSaveModalOpen(true)}
              className="flex items-center gap-1 px-2.5 py-1 text-xs bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-300 rounded-md transition-colors"
              title="Save to favorites"
            >
              <Bookmark className="w-3.5 h-3.5" />
              <span>Save</span>
            </button>
          )}
          <button
            onClick={handleExecute}
            disabled={executing || !sql.trim()}
            className="flex items-center gap-1 px-3 py-1 text-xs font-semibold bg-zinc-700 hover:bg-zinc-600 text-white rounded-md shadow-md shadow-black/10 transition-colors disabled:opacity-50"
          >
            {executing ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <Play className="w-3.5 h-3.5 fill-current" />
            )}
            <span>Execute</span>
          </button>
        </div>
      </div>

      {/* Main Editor Text Area */}
      <div className="flex-1 relative bg-slate-950/40">
        <textarea
          value={sql}
          onChange={(e) => setSql(e.target.value)}
          placeholder="No SQL query generated yet. Ask a question above or write your own SELECT query here..."
          className="w-full h-full bg-transparent p-4 font-mono text-xs text-zinc-350 placeholder-slate-600 focus:outline-none resize-none leading-relaxed"
          spellCheck="false"
        />
        
        {/* Validation Errors overlayed inside the editor bottom */}
        {validationError && (
          <div className="absolute bottom-3 left-3 right-3 p-2.5 bg-rose-950/30 border border-rose-900/60 text-rose-300 rounded-md text-[11px] flex items-start gap-1.5 leading-snug">
            <XCircle className="w-3.5 h-3.5 text-rose-400 shrink-0 mt-0.5" />
            <span>{validationError}</span>
          </div>
        )}
      </div>

      {/* Save to Favorites Dialog Modal */}
      {saveModalOpen && (
        <div className="fixed inset-0 bg-slate-950/60 backdrop-blur-sm flex items-center justify-center p-4 z-50 animate-fade-in">
          <form 
            onSubmit={handleSaveSubmit}
            className="w-full max-w-sm bg-slate-900 border border-slate-800 rounded-xl p-5 shadow-2xl flex flex-col gap-4"
          >
            <div className="flex items-center gap-2">
              <Bookmark className="w-5 h-5 text-zinc-400" />
              <span className="font-semibold text-slate-200">Save Query to Favorites</span>
            </div>
            <p className="text-xs text-slate-400">
              Give this query a name so you can quickly retrieve and re-run it later.
            </p>
            
            <div className="flex flex-col gap-1">
              <label className="text-[10px] uppercase font-bold text-slate-500">Query Name</label>
              <input
                type="text"
                autoFocus
                required
                value={favoriteName}
                onChange={(e) => setFavoriteName(e.target.value)}
                placeholder="e.g., Monthly Revenue Summary"
                className="bg-slate-950 border border-slate-800 focus:border-zinc-500 rounded-md px-3 py-2 text-xs text-slate-200 focus:outline-none"
              />
            </div>

            <div className="flex items-center justify-end gap-2 mt-2">
              <button
                type="button"
                onClick={() => setSaveModalOpen(false)}
                className="px-3 py-1.5 text-xs text-slate-400 hover:text-slate-200"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-3 py-1.5 text-xs font-semibold bg-zinc-700 hover:bg-zinc-600 text-white rounded-md"
              >
                Confirm Save
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
