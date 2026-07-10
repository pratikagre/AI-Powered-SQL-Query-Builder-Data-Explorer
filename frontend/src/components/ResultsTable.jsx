import React, { useState, useEffect } from "react";
import { Download, ChevronLeft, ChevronRight, ChevronsLeft, ChevronsRight, ArrowUpDown, Table, Loader2 } from "lucide-react";

export default function ResultsTable({ 
  columns = [], 
  rows = [], 
  totalRows = 0, 
  page = 1, 
  pageSize = 20, 
  onPageChange,
  executing 
}) {
  const [colWidths, setColWidths] = useState({});
  const [sortConfig, setSortConfig] = useState({ key: null, direction: 'asc' });
  const [sortedRows, setSortedRows] = useState([]);

  // Initialize sorted rows and clear on columns change
  useEffect(() => {
    setSortedRows(rows);
  }, [rows]);

  const totalPages = Math.ceil(totalRows / pageSize) || 1;

  // Drag-to-Resize Columns Handler
  const handleResizeStart = (colName, e) => {
    e.preventDefault();
    const startX = e.clientX;
    const startWidth = colWidths[colName] || 160;

    const handleMouseMove = (moveEvent) => {
      const newWidth = Math.max(90, startWidth + (moveEvent.clientX - startX));
      setColWidths(prev => ({
        ...prev,
        [colName]: newWidth
      }));
    };

    const handleMouseUp = () => {
      document.removeEventListener("mousemove", handleMouseMove);
      document.removeEventListener("mouseup", handleMouseUp);
    };

    document.addEventListener("mousemove", handleMouseMove);
    document.addEventListener("mouseup", handleMouseUp);
  };

  // Sort rows client-side for the current page
  const handleSort = (colIndex, colName) => {
    let direction = 'asc';
    if (sortConfig.key === colIndex && sortConfig.direction === 'asc') {
      direction = 'desc';
    }
    setSortConfig({ key: colIndex, direction });

    const sorted = [...rows].sort((a, b) => {
      const valA = a[colIndex];
      const valB = b[colIndex];

      if (valA === null || valA === undefined) return 1;
      if (valB === null || valB === undefined) return -1;

      if (typeof valA === 'number' && typeof valB === 'number') {
        return direction === 'asc' ? valA - valB : valB - valA;
      }

      const strA = String(valA).toLowerCase();
      const strB = String(valB).toLowerCase();

      if (strA < strB) return direction === 'asc' ? -1 : 1;
      if (strA > strB) return direction === 'asc' ? 1 : -1;
      return 0;
    });

    setSortedRows(sorted);
  };

  // CSV Export Utility using Blob
  const exportToCSV = () => {
    if (rows.length === 0) return;

    const escapeCSV = (val) => {
      if (val === null || val === undefined) return "";
      const str = String(val);
      if (str.includes(",") || str.includes('"') || str.includes("\n") || str.includes("\r")) {
        return `"${str.replace(/"/g, '""')}"`;
      }
      return str;
    };

    const csvLines = [];
    // Add Headers
    csvLines.push(columns.map(escapeCSV).join(","));
    // Add Rows
    rows.forEach(row => {
      csvLines.push(row.map(escapeCSV).join(","));
    });

    const csvContent = csvLines.join("\n");
    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    
    const link = document.createElement("a");
    link.setAttribute("href", url);
    link.setAttribute("download", `data_export_${Date.now()}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  return (
    <div className="glass-panel border border-slate-800 rounded-xl overflow-hidden shadow-xl flex flex-col flex-1 min-h-[350px]">
      {/* Table Header Controls */}
      <div className="px-4 py-3 bg-slate-900/50 border-b border-slate-800 flex items-center justify-between flex-wrap gap-2">
        <div className="flex items-center gap-2">
          <Table className="w-4 h-4 text-zinc-400" />
          <span className="text-xs font-semibold text-slate-300">Query Results</span>
          {totalRows > 0 && (
            <span className="text-[10px] bg-slate-800 px-2 py-0.5 rounded-full text-slate-400 border border-slate-700">
              {totalRows} records found
            </span>
          )}
        </div>

        {rows.length > 0 && !executing && (
          <button
            onClick={exportToCSV}
            className="flex items-center gap-1.5 px-2.5 py-1 text-xs bg-slate-850 hover:bg-slate-750 text-slate-200 rounded-md border border-slate-700 transition-colors"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Export CSV</span>
          </button>
        )}
      </div>

      {/* Main Grid Viewport */}
      <div className="flex-1 overflow-auto relative">
        {executing ? (
          <div className="absolute inset-0 flex flex-col items-center justify-center bg-slate-950/20 gap-3">
            <Loader2 className="w-8 h-8 animate-spin text-zinc-400" />
            <span className="text-xs text-slate-400">Executing sandboxed query...</span>
          </div>
        ) : columns.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center p-8 text-center">
            <Table className="w-8 h-8 text-slate-700 mb-2" />
            <p className="text-xs text-slate-500 max-w-xs">
              Execute a valid SELECT statement to display records in this table.
            </p>
          </div>
        ) : rows.length === 0 ? (
          <div className="h-full flex items-center justify-center p-8 text-center text-xs text-slate-500">
            No rows returned. The query executed successfully but matching dataset was empty.
          </div>
        ) : (
          <table className="w-full border-collapse text-left text-xs table-fixed">
            <thead className="sticky top-0 bg-slate-900 z-10 select-none">
              <tr className="border-b border-slate-850">
                {columns.map((colName, idx) => {
                  const width = colWidths[colName] || 160;
                  return (
                    <th
                      key={idx}
                      style={{ width }}
                      className="p-3 bg-slate-900 text-slate-400 font-semibold relative group"
                    >
                      <button
                        onClick={() => handleSort(idx, colName)}
                        className="w-full flex items-center justify-between text-left hover:text-slate-200 transition-colors"
                      >
                        <span className="truncate pr-2">{colName}</span>
                        <ArrowUpDown className="w-3 h-3 text-slate-600 shrink-0 group-hover:text-slate-400" />
                      </button>
                      
                      {/* Resize Handle */}
                      <div
                        onMouseDown={(e) => handleResizeStart(colName, e)}
                        className="absolute right-0 top-0 bottom-0 w-1.5 cursor-col-resize hover:bg-zinc-500/50 transition-colors"
                      />
                    </th>
                  );
                })}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-850/40 bg-slate-950/10 font-mono text-[11px]">
              {sortedRows.map((row, rowIdx) => (
                <tr key={rowIdx} className="hover:bg-slate-900/35 transition-colors">
                  {row.map((cell, cellIdx) => (
                    <td
                      key={cellIdx}
                      className="p-3 truncate text-slate-300"
                      title={cell !== null ? String(cell) : "NULL"}
                    >
                      {cell === null ? (
                        <span className="text-slate-600 italic">NULL</span>
                      ) : (
                        String(cell)
                      )}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Pagination Bar */}
      {columns.length > 0 && rows.length > 0 && !executing && (
        <div className="px-4 py-3 border-t border-slate-850 bg-slate-900/30 flex items-center justify-between flex-wrap gap-2 text-xs text-slate-400">
          <span className="text-[11px]">
            Showing page <span className="font-semibold text-slate-200">{page}</span> of{" "}
            <span className="font-semibold text-slate-200">{totalPages}</span>
          </span>

          <div className="flex items-center gap-1">
            <button
              onClick={() => onPageChange(1)}
              disabled={page === 1}
              className="p-1.5 rounded-md hover:bg-slate-800 text-slate-400 hover:text-slate-200 disabled:opacity-30 disabled:pointer-events-none transition-colors"
              title="First Page"
            >
              <ChevronsLeft className="w-4 h-4" />
            </button>
            <button
              onClick={() => onPageChange(page - 1)}
              disabled={page === 1}
              className="p-1.5 rounded-md hover:bg-slate-800 text-slate-400 hover:text-slate-200 disabled:opacity-30 disabled:pointer-events-none transition-colors"
              title="Previous Page"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <span className="px-3 py-1 bg-slate-900 border border-slate-800 rounded-md text-[11px] text-slate-200 font-medium">
              {page}
            </span>
            <button
              onClick={() => onPageChange(page + 1)}
              disabled={page === totalPages}
              className="p-1.5 rounded-md hover:bg-slate-800 text-slate-400 hover:text-slate-200 disabled:opacity-30 disabled:pointer-events-none transition-colors"
              title="Next Page"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
            <button
              onClick={() => onPageChange(totalPages)}
              disabled={page === totalPages}
              className="p-1.5 rounded-md hover:bg-slate-800 text-slate-400 hover:text-slate-200 disabled:opacity-30 disabled:pointer-events-none transition-colors"
              title="Last Page"
            >
              <ChevronsRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
