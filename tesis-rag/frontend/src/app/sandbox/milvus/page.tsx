"use client";

import React, { useState } from "react";

export default function MilvusSandbox() {
  const [query, setQuery] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSearch = async () => {
    if (!query) return;
    setIsLoading(true);
    setResult(null);
    setError(null);

    const apiUrl = typeof window !== "undefined" ? `${window.location.protocol}//${window.location.hostname}:18005` : "http://localhost:18005";
    
    try {
      // Usamos POST con query param por simplicidad, pero podría ser URLSearchParams
      const res = await fetch(`${apiUrl}/sandbox/milvus?query=${encodeURIComponent(query)}`, {
        method: "POST",
      });
      
      const data = await res.json();
      if (!res.ok || data.status === "error") throw new Error(data.message || await res.text());
      setResult(data);
    } catch (err: any) {
      setError(err.message || "Error al buscar en Milvus");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <main className="min-h-screen bg-[#0B1120] text-slate-200 font-sans p-4 md:p-8">
      <div className="max-w-7xl mx-auto space-y-8">
        
        <header className="border-b border-slate-800 pb-6 flex justify-between items-end">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="bg-emerald-600/20 text-emerald-400 border border-emerald-500/30 px-2 py-0.5 rounded text-[10px] font-black tracking-widest uppercase">
                Sandbox Mode
              </span>
              <span className="bg-blue-600/20 text-blue-400 border border-blue-500/30 px-2 py-0.5 rounded text-[10px] font-black tracking-widest uppercase">
                Fase 2: Retrieval
              </span>
            </div>
            <h1 className="text-3xl font-black tracking-tight text-white flex items-center gap-3">
              Milvus Vector DB: Semantic Search
            </h1>
            <p className="text-slate-400 mt-2 text-sm max-w-2xl leading-relaxed">
              Esta interfaz aísla el motor de búsqueda. Ingresa una consulta en lenguaje natural para demostrar cómo Milvus
              y los modelos de embeddings encuentran la jurisprudencia o los hechos relevantes por <i>significado</i> y no por palabras clave exactas.
              <br/><br/>
              <strong className="text-emerald-500">Importante:</strong> Debes haber procesado al menos un documento en la pantalla principal antes para que haya datos en la base.
            </p>
          </div>
          <a href="/" className="text-sm font-bold text-slate-500 hover:text-white transition-colors border border-slate-700 px-4 py-2 rounded-lg">
             Volver al RAG Principal
          </a>
        </header>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
          
          <div className="lg:col-span-4 space-y-6">
            <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl">
                <div className="space-y-4">
                  <label className="text-xs font-bold text-slate-400 uppercase tracking-widest">Query Semántica</label>
                  <textarea 
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    placeholder="Ej: Condiciones de pago y montos estipulados..."
                    className="w-full bg-black border border-slate-700 rounded-xl p-4 text-sm text-emerald-300 focus:outline-none focus:border-emerald-500 h-32 resize-none"
                  />
                </div>
                <button 
                  onClick={handleSearch}
                  disabled={!query || isLoading}
                  className="w-full mt-4 bg-emerald-600 text-white py-3 rounded-xl font-bold tracking-wide hover:bg-emerald-500 disabled:bg-slate-800 disabled:text-slate-500 transition-all active:scale-95 uppercase text-sm"
                >
                  {isLoading ? "Buscando Vectores..." : "Ejecutar Búsqueda"}
                </button>
                {error && <p className="mt-4 text-xs text-red-400 bg-red-950/50 p-3 rounded-lg border border-red-900/50">{error}</p>}
            </div>

            <div className="bg-slate-900/50 border border-slate-800 p-6 rounded-2xl text-xs text-slate-400 space-y-3 leading-relaxed">
              <h3 className="font-bold text-slate-300 uppercase tracking-widest text-[10px]">¿Qué buscar en esta demo?</h3>
              <p>👉 <strong>Semantic Similarity:</strong> Observa cómo los fragmentos devueltos responden al contexto de tu pregunta, incluso si usan sinónimos.</p>
              <p>👉 <strong>Scores de Distancia:</strong> Revisa el score (IP - Inner Product) para entender la confianza que tiene el sistema en cada fragmento de evidencia.</p>
            </div>
          </div>

          <div className="lg:col-span-8">
            <div className="bg-black border border-slate-800 rounded-2xl h-full min-h-[600px] flex flex-col overflow-hidden shadow-2xl">
              <div className="bg-slate-900 px-4 py-3 border-b border-slate-800 flex items-center justify-between">
                <span className="text-slate-500 text-[10px] font-mono tracking-widest uppercase">Resultados Milvus (Top-K)</span>
              </div>

              <div className="p-0 flex-1 overflow-auto bg-[#0d1117] text-slate-300 font-mono text-xs custom-scrollbar relative">
                {!result && !isLoading && (
                  <div className="absolute inset-0 flex flex-col items-center justify-center opacity-30">
                    <svg className="w-16 h-16 mb-4 text-emerald-500" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" /></svg>
                    <p className="tracking-widest uppercase">Esperando query...</p>
                  </div>
                )}
                
                {isLoading && (
                  <div className="absolute inset-0 flex flex-col items-center justify-center opacity-70">
                    <div className="w-16 h-16 border-4 border-emerald-500/20 border-t-emerald-500 rounded-full animate-spin"></div>
                    <p className="mt-6 tracking-widest uppercase text-emerald-400 animate-pulse text-[10px]">Calculando distancias vectoriales...</p>
                  </div>
                )}

                {result && (
                  <div className="p-6 space-y-6">
                    <div className="text-[10px] font-bold text-slate-500 uppercase tracking-widest border-b border-slate-800 pb-2 flex justify-between">
                      <span>Query Original</span>
                      <span className="text-emerald-400">"{result.query}"</span>
                    </div>

                    <div className="space-y-4">
                      {result.results.length === 0 ? (
                        <p className="text-center text-slate-500 italic mt-10">No se encontraron resultados relevantes.</p>
                      ) : (
                        result.results.map((hit: any, i: number) => (
                          <div key={i} className="bg-[#161b22] border border-slate-800 rounded-xl p-5 hover:border-emerald-500/50 transition-colors relative">
                            <div className="absolute top-0 right-0 bg-slate-800 px-3 py-1 text-[10px] rounded-bl-xl text-slate-300 font-bold flex gap-3">
                              <span>Rank: #{i+1}</span>
                              <span className="text-emerald-400">Score: {hit.score}</span>
                            </div>
                            <div className="mt-4 text-sm font-sans text-slate-300 leading-relaxed border-l-2 border-emerald-500 pl-4">
                              {hit.text}
                            </div>
                          </div>
                        ))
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
