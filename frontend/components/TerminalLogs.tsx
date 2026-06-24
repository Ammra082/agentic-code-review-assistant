'use client';

import { useEffect, useRef, useState } from 'react';

interface Props {
  jobId: string;
}

export default function TerminalLogs({ jobId }: Props) {
  const [logs, setLogs] = useState<string[]>([]);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Construct ws url from standard base url
    const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
    const wsUrl = apiUrl.replace(/^http/, 'ws') + `/review/${jobId}/logs`;
    
    const ws = new WebSocket(wsUrl);
    
    ws.onmessage = (event) => {
      setLogs((prev) => [...prev, event.data]);
    };
    
    ws.onerror = (err) => {
      console.error("WebSocket Error:", err);
    };

    return () => {
      ws.close();
    };
  }, [jobId]);

  useEffect(() => {
    // Auto-scroll to bottom
    if (bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [logs]);

  return (
    <div className="glass-card p-0 overflow-hidden border border-border mt-6">
      <div className="bg-surface-2 px-4 py-2 border-b border-border flex items-center gap-2">
        <div className="flex gap-1.5">
          <div className="w-2.5 h-2.5 rounded-full bg-red-500/50" />
          <div className="w-2.5 h-2.5 rounded-full bg-amber-500/50" />
          <div className="w-2.5 h-2.5 rounded-full bg-green-500/50" />
        </div>
        <span className="text-xs text-muted font-mono tracking-wider uppercase ml-2">Agent Terminal</span>
      </div>
      <div className="p-4 bg-void/80 h-64 overflow-y-auto font-mono text-xs sm:text-sm leading-relaxed">
        {logs.length === 0 ? (
          <div className="text-muted italic flex items-center gap-2">
            <span className="w-2 h-2 bg-indigo-500 rounded-full animate-pulse" />
            Waiting for agent logs...
          </div>
        ) : (
          logs.map((log, i) => (
            <div key={i} className="mb-1">
              <span className="text-green-400 mr-2">$</span>
              <span className={log.includes('[ERROR]') ? 'text-red-400' : log.includes('[WARNING]') ? 'text-amber-400' : 'text-indigo-200'}>
                {log}
              </span>
            </div>
          ))
        )}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}
