"use client";

import React, { useState } from "react";

export default function GatingSandbox() {
  const [checklistData, setChecklistData] = useState(JSON.stringify([
    {
      "requirement_id": "req_firma",
      "critical": true,
      "status": "cumple",
      "citations": ["Firma encontrada en la última página"],
      "missing": []
    },
    {
      "requirement_id": "req_monto",
      "critical": true,
      "status": "falta_evidencia",
      "citations": [],
      "missing": ["Monto específico del pagaré"]
    }
  ], null, 2));

  const [isLoading, setIsLoading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const handleTest = async () => {
    setIsLoading(true);
    setResult(null);
    setError(null);

    let parsedPayload;
    try {
      parsedPayload = JSON.parse(checklistData);
    } catch (e) {
      setError("El JSON ingresado no es válido.");
      setIsLoading(false);
      return;
    }

    const apiUrl = typeof window !== "undefined" ? `${window.location.protocol}//${window.location.hostname}:18005` : "http://localhost:18005";
    
    try {
      const res = await fetch(`${apiUrl}/sandbox/gating`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ checklist: parsedPayload, scores: [0.99] }),
      });
      
      const data = await res.json();
      if (!res.ok || data.status === "error") throw new Error(data.detail || data.message || "Error desconocido");
      setResult(data);
    } catch (err: any) {
      setError(err.message || "Error al ejecutar el Gating");
    } finally {
      setIsLoading(false);
    }
  };

  const loadScenario = (type: string) => {
    if (type === 'success') {
      setChecklistData(JSON.stringify([
        { "requirement_id": "req_firma", "critical": true, "status": "cumple", "citations": ["Firma OK"], "missing": [] },
        { "requirement_id": "req_monto", "critical": true, "status": "cumple", "citations": ["$10k OK"], "missing": [] }
      ], null, 2));
    } else if (type === 'missing_critical') {
      setChecklistData(JSON.stringify([
        { "requirement_id": "req_firma", "critical": true, "status": "cumple", "citations": ["Firma OK"], "missing": [] },
        { "requirement_id": "req_monto", "critical": true, "status": "falta_evidencia", "citations": [], "missing": ["Monto adeudado"] }
      ], null, 2));
    } else if (type === 'missing_citation') {
      setChecklistData(JSON.stringify([
        { "requirement_id": "req_firma", "critical": true, "status": "cumple", "citations": [], "missing": [] }
      ], null, 2));
    }
  };

  return (
    <main className="min-h-screen bg-[#0B1120] text-slate-200 font-sans p-4 md:p-8">
      <div className="max-w-7xl mx-auto space-y-8">
        
        <header className="border-b border-slate-800 pb-6 flex justify-between items-end">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="bg-amber-600/20 text-amber-400 border border-amber-500/30 px-2 py-0.5 rounded text-[10px] font-black tracking-widest uppercase">
                Sandbox Mode
              </span>
              <span className="bg-blue-600/20 text-blue-400 border border-blue-500/30 px-2 py-0.5 rounded text-[10px] font-black tracking-widest uppercase">
                Fase 4: Gating Matemático
              </span>
            </div>
            <h1 className="text-3xl font-black tracking-tight text-white flex items-center gap-3">
              Neurosymbolic Gating: Reglas Duras
            </h1>
            <p className="text-slate-400 mt-2 text-sm max-w-2xl leading-relaxed">
              Esta interfaz aísla el motor de seguridad que previene las alucinaciones de la IA. Modifica el JSON de entrada o carga
              escenarios predefinidos para ver cómo el sistema bloquea decisiones cuando falta evidencia crítica o no hay citas.
            </p>
          </div>
          <a href="/" className="text-sm font-bold text-slate-500 hover:text-white transition-colors border border-slate-700 px-4 py-2 rounded-lg">
             Volver al RAG Principal
          </a>
        </header>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
          
          <div className="lg:col-span-5 space-y-6">
            <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl flex flex-col h-full">
                
                <div className="flex gap-2 mb-4">
                  <button onClick={() => loadScenario('success')} className="text-[10px] font-bold uppercase tracking-wider bg-slate-800 hover:bg-slate-700 px-3 py-1.5 rounded">Caso Ideal</button>
                  <button onClick={() => loadScenario('missing_critical')} className="text-[10px] font-bold uppercase tracking-wider bg-slate-800 hover:bg-slate-700 px-3 py-1.5 rounded">Falta Evidencia</button>
                  <button onClick={() => loadScenario('missing_citation')} className="text-[10px] font-bold uppercase tracking-wider bg-slate-800 hover:bg-slate-700 px-3 py-1.5 rounded">Alucinación (Sin Cita)</button>
                </div>

                <label className="text-xs font-bold text-slate-400 uppercase tracking-widest mb-2 block">Payload Simulado de la IA (JSON)</label>
                <textarea 
                  value={checklistData}
                  onChange={(e) => setChecklistData(e.target.value)}
                  className="w-full flex-1 bg-black border border-slate-700 rounded-xl p-4 text-xs font-mono text-amber-300 focus:outline-none focus:border-amber-500 min-h-[300px] resize-none"
                />
                
                <button 
                  onClick={handleTest}
                  disabled={isLoading}
                  className="w-full mt-4 bg-amber-600 text-slate-900 py-3 rounded-xl font-bold tracking-wide hover:bg-amber-500 disabled:bg-slate-800 disabled:text-slate-500 transition-all active:scale-95 uppercase text-sm"
                >
                  {isLoading ? "Evaluando Reglas..." : "Ejecutar Motor de Gating"}
                </button>
                {error && <p className="mt-4 text-xs text-red-400 bg-red-950/50 p-3 rounded-lg border border-red-900/50">{error}</p>}
            </div>
          </div>

          <div className="lg:col-span-7">
            <div className="bg-black border border-slate-800 rounded-2xl h-full min-h-[600px] flex flex-col overflow-hidden shadow-2xl">
              <div className="bg-slate-900 px-4 py-3 border-b border-slate-800 flex items-center justify-between">
                <span className="text-slate-500 text-[10px] font-mono tracking-widest uppercase">Decisión del Motor (Output Seguro)</span>
              </div>

              <div className="p-0 flex-1 overflow-auto bg-[#0d1117] text-slate-300 font-mono text-xs relative">
                {!result && !isLoading && (
                  <div className="absolute inset-0 flex flex-col items-center justify-center opacity-30">
                    <svg className="w-16 h-16 mb-4 text-amber-500" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" /></svg>
                    <p className="tracking-widest uppercase">Esperando payload...</p>
                  </div>
                )}
                
                {isLoading && (
                  <div className="absolute inset-0 flex flex-col items-center justify-center opacity-70">
                    <div className="w-16 h-16 border-4 border-amber-500/20 border-t-amber-500 rounded-full animate-spin"></div>
                    <p className="mt-6 tracking-widest uppercase text-amber-400 animate-pulse text-[10px]">Calculando heurísticas...</p>
                  </div>
                )}

                {result && (
                  <div className="p-8">
                    <div className={`p-8 rounded-2xl border-2 ${result.allow_decision ? 'bg-green-950/30 border-green-500/50' : 'bg-red-950/30 border-red-500/50'}`}>
                      <div className={`text-4xl font-black uppercase tracking-tighter mb-6 ${result.allow_decision ? 'text-green-400' : 'text-red-500'}`}>
                        {result.gating_result.action}
                      </div>
                      
                      {result.allow_decision ? (
                        <p className="text-lg text-green-300/80 font-sans leading-relaxed">
                          {result.gating_result.rationale}
                        </p>
                      ) : (
                        <div className="space-y-6">
                           <div>
                              <h4 className="text-red-400 font-bold uppercase tracking-widest text-[10px] mb-3">Razones del Bloqueo:</h4>
                              <ul className="space-y-2">
                                {result.gating_result.reasons.map((r: string, i: number) => (
                                  <li key={i} className="flex gap-3 text-red-300 font-sans bg-red-900/20 p-3 rounded border border-red-900/50">
                                    <span className="font-bold">❌</span> {r}
                                  </li>
                                ))}
                              </ul>
                           </div>

                           {result.gating_result.missing && result.gating_result.missing.length > 0 && result.gating_result.missing[0].length > 0 && (
                             <div className="pt-4 border-t border-red-900/50">
                                <h4 className="text-red-400 font-bold uppercase tracking-widest text-[10px] mb-3">Reportado al Usuario (Datos Faltantes):</h4>
                                <div className="flex flex-wrap gap-2">
                                  {result.gating_result.missing.flat().map((m: string, i: number) => (
                                    <span key={i} className="bg-red-950 border border-red-800 text-red-200 px-3 py-1 rounded text-xs">
                                      {m}
                                    </span>
                                  ))}
                                </div>
                             </div>
                           )}
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
