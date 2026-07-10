import React, { useState, useEffect } from "react";
import { Database, Shield, Zap, HelpCircle, History, Star, Sparkles } from "lucide-react";
import SchemaBrowser from "./components/SchemaBrowser";
import PromptConsole from "./components/PromptConsole";
import SQLEditor from "./components/SQLEditor";
import ResultsTable from "./components/ResultsTable";
import QueryHistory from "./components/QueryHistory";

const BACKEND_URL = "http://localhost:8000";

export default function App() {
  // Database tables & columns
  const [tables, setTables] = useState([]);
  
  // Console Inputs and state
  const [prompt, setPrompt] = useState("");
  const [sql, setSql] = useState("");
  const [originalPrompt, setOriginalPrompt] = useState("");
  
  // Execution results and state
  const [results, setResults] = useState({ columns: [], rows: [], total_rows: 0, execution_time_ms: 0 });
  const [page, setPage] = useState(1);
  const pageSize = 20;

  // Loader and Error flags
  const [generating, setGenerating] = useState(false);
  const [executing, setExecuting] = useState(false);
  const [llmError, setLlmError] = useState(null);
  const [validationError, setValidationError] = useState(null);

  // History & Bookmarks
  const [history, setHistory] = useState([]);
  const [savedQueries, setSavedQueries] = useState([]);

  // Fetch schema details from database catalogs
  const fetchSchema = async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/schema/tables`);
      if (!response.ok) throw new Error("Failed to load schema.");
      const data = await response.json();
      setTables(data.tables || []);
    } catch (e) {
      console.error("Schema fetch error:", e);
    }
  };

  // Fetch query run history
  const fetchHistory = async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/query/history`);
      if (response.ok) {
        const data = await response.json();
        setHistory(data);
      }
    } catch (e) {
      console.error("History fetch error:", e);
    }
  };

  // Fetch saved favorite queries
  const fetchSaved = async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/query/saved`);
      if (response.ok) {
        const data = await response.json();
        setSavedQueries(data);
      }
    } catch (e) {
      console.error("Saved queries fetch error:", e);
    }
  };

  // Load everything on mount
  useEffect(() => {
    fetchSchema();
    fetchHistory();
    fetchSaved();
  }, []);

  // Generate SQL translation via backend LLM integration
  const handleGenerateSQL = async () => {
    if (!prompt.trim()) return;
    setGenerating(true);
    setLlmError(null);
    setValidationError(null);
    setSql("");

    try {
      const response = await fetch(`${BACKEND_URL}/api/query/generate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt }),
      });

      const data = await response.json();

      if (data.error) {
        setLlmError(data.error);
      } else if (data.sql) {
        setSql(data.sql);
        setOriginalPrompt(prompt);
      } else {
        setLlmError("No SQL query returned from the AI model.");
      }
    } catch (e) {
      setLlmError("Network error. Make sure the backend server is running.");
    } finally {
      setGenerating(false);
    }
  };

  // Execute SELECT SQL statement against Sandbox DB
  const handleExecuteSQL = async (targetPage = 1) => {
    if (!sql.trim()) return;
    setExecuting(true);
    setValidationError(null);
    if (targetPage === 1) {
      setResults({ columns: [], rows: [], total_rows: 0, execution_time_ms: 0 });
    }

    try {
      const response = await fetch(`${BACKEND_URL}/api/query/execute`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          sql_query: sql,
          page: targetPage,
          page_size: pageSize
        })
      });

      const data = await response.json();

      if (data.error) {
        setValidationError(data.error);
        setResults({ columns: [], rows: [], total_rows: 0, execution_time_ms: 0 });
      } else {
        setResults({
          columns: data.columns,
          rows: data.rows,
          total_rows: data.total_rows,
          execution_time_ms: data.execution_time_ms
        });
        setPage(targetPage);
      }
    } catch (e) {
      setValidationError("Failed to communicate with sandbox execution API.");
    } finally {
      setExecuting(false);
      fetchHistory(); // Refresh history panel
    }
  };

  // Bookmark active query
  const handleSaveFavorite = async (name) => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/query/save`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name,
          prompt: originalPrompt || "Custom Manual Query",
          sql_query: sql
        })
      });

      if (response.ok) {
        fetchSaved();
      } else {
        const data = await response.json();
        alert(`Failed to save: ${data.detail || "Unknown error"}`);
      }
    } catch (e) {
      alert("Failed to save query due to network error.");
    }
  };

  // Delete bookmarked query
  const handleDeleteFavorite = async (queryId) => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/query/saved/${queryId}`, {
        method: "DELETE"
      });
      if (response.ok) {
        fetchSaved();
      }
    } catch (e) {
      console.error("Failed to delete saved query:", e);
    }
  };

  // Load a query template or history item
  const handleLoadQuery = (selectedPrompt, selectedSql) => {
    setPrompt(selectedPrompt);
    setSql(selectedSql);
    setOriginalPrompt(selectedPrompt);
    setResults({ columns: [], rows: [], total_rows: 0, execution_time_ms: 0 });
    setValidationError(null);
    setLlmError(null);
  };

  // Page index trigger
  const handlePageChange = (newPage) => {
    handleExecuteSQL(newPage);
  };

  return (
    <div className="flex flex-col min-h-screen">
      {/* Navigation Topbar Header */}
      <header className="px-6 py-4 bg-slate-950/70 border-b border-slate-900 flex items-center justify-between sticky top-0 z-40 backdrop-blur-md">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-zinc-800 border border-zinc-700 rounded-lg shadow-md shadow-black/10">
            <Zap className="w-5 h-5 text-zinc-300 fill-current" />
          </div>
          <div>
            <h1 className="text-base font-bold text-slate-100 tracking-tight">AI SQL Data Explorer</h1>
            <p className="text-[10px] text-slate-500 font-medium uppercase tracking-wider">AI-Powered SQL Builder & Sandbox</p>
          </div>
        </div>

        {/* Security Badge */}
        <div className="flex items-center gap-2 px-3 py-1.5 bg-zinc-800 border border-zinc-700 text-xs text-zinc-300 rounded-full font-medium shadow-md shadow-black/10">
          <Shield className="w-4 h-4 text-zinc-400" />
          <span>Strict Read-Only Sandboxed</span>
        </div>
      </header>

      {/* Main Workspace Dashboard Grid */}
      <main className="flex-1 p-6 grid grid-cols-1 lg:grid-cols-4 gap-6 overflow-hidden max-w-[1600px] w-full mx-auto">
        {/* Sidebar Left Column: Schema Browser */}
        <div className="lg:col-span-1 h-[calc(100vh-140px)] min-h-[400px]">
          <SchemaBrowser 
            tables={tables} 
            onUploadSuccess={fetchSchema}
            backendUrl={BACKEND_URL}
          />
        </div>

        {/* Center Columns: Prompt & SQL Editor & Results */}
        <div className="lg:col-span-2 flex flex-col gap-6 h-[calc(100vh-140px)] min-h-[600px]">
          <PromptConsole 
            prompt={prompt}
            setPrompt={setPrompt}
            onGenerate={handleGenerateSQL}
            generating={generating}
            llmError={llmError}
          />

          <SQLEditor 
            sql={sql}
            setSql={setSql}
            onExecute={() => handleExecuteSQL(1)}
            executing={executing}
            onSave={handleSaveFavorite}
            originalPrompt={originalPrompt}
            validationError={validationError}
          />

          <ResultsTable 
            columns={results.columns}
            rows={results.rows}
            totalRows={results.total_rows}
            page={page}
            pageSize={pageSize}
            onPageChange={handlePageChange}
            executing={executing}
          />
        </div>

        {/* Sidebar Right Column: Query History & Favorites */}
        <div className="lg:col-span-1 h-[calc(100vh-140px)] min-h-[400px]">
          <QueryHistory 
            history={history}
            savedQueries={savedQueries}
            onSelectQuery={handleLoadQuery}
            onDeleteSaved={handleDeleteFavorite}
          />
        </div>
      </main>
    </div>
  );
}
