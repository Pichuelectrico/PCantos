"use client";

import React, { useState } from "react";

export default function DoclingSandbox() {
  const [file, setFile] = useState<File | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const handleUpload = async () => {
    if (!file) return;
    setIsLoading(true);
    setResult(null);
    setError(null);

    const formData = new FormData();
    formData.append("file", file);

    const apiUrl = typeof window !== "undefined" ? `${window.location.protocol}//${window.location.hostname}:18005` : "http://localhost:18005";
    
    try {
      const res = await fetch(`${apiUrl}/sandbox/docling`, {
        method: "POST",
        body: formData,
      });
      
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      setResult(data);
    } catch (err: any) {
      setError(err.message || "Error al procesar el archivo");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <main className="min-h-screen bg-[#0B1120] text-slate-200 font-sans p-4 md:p-8">
      <div className="max-w-7xl mx-auto space-y-8">
        
        {/* HEADER */}
        <header className="border-b border-slate-800 pb-6 flex justify-between items-end">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="bg-purple-600/20 text-purple-400 border border-purple-500/30 px-2 py-0.5 rounded text-[10px] font-black tracking-widest uppercase">
                Sandbox Mode
              </span>
              <span className="bg-blue-600/20 text-blue-400 border border-blue-500/30 px-2 py-0.5 rounded text-[10px] font-black tracking-widest uppercase">
                Fase 1: Ingesta
              </span>
            </div>
            <h1 className="text-3xl font-black tracking-tight text-white flex items-center gap-3">
              IBM Docling: Layout-Aware Chunking
            </h1>
            <p className="text-slate-400 mt-2 text-sm max-w-2xl leading-relaxed">
              Esta interfaz aísla el motor de extracción profunda. Sube un PDF para demostrar cómo Docling 
              identifica la jerarquía visual del documento (títulos, listas, tablas) y realiza un <i>chunking</i> inteligente en lugar de un corte ciego por caracteres.
            </p>
          </div>
          <a href="/" className="text-sm font-bold text-slate-500 hover:text-white transition-colors border border-slate-700 px-4 py-2 rounded-lg">
             Volver al RAG Principal
          </a>
        </header>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
          
          {/* COLUMNA IZQUIERDA: INPUT */}
          <div className="lg:col-span-4 space-y-6">
            <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl">
               <div 
                  className={`border-2 border-dashed rounded-xl p-8 text-center transition-all cursor-pointer ${file ? 'border-purple-500 bg-purple-900/10' : 'border-slate-700 hover:border-slate-500 hover:bg-slate-800/50'}`}
                  onDragOver={(e) => e.preventDefault()}
                  onDrop={(e) => {
                    e.preventDefault();
                    if (e.dataTransfer.files[0]) setFile(e.dataTransfer.files[0]);
                  }}
                >
                  <div className="mb-4 flex justify-center text-slate-500">
                     <svg className="w-10 h-10" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" /></svg>
                  </div>
                  <p className="text-sm font-medium">
                    {file ? <span className="text-purple-400">{file.name}</span> : "Arrastra el PDF jurídico aquí"}
                  </p>
                </div>
                <button 
                  onClick={handleUpload}
                  disabled={!file || isLoading}
                  className="w-full mt-4 bg-purple-600 text-white py-3 rounded-xl font-bold tracking-wide hover:bg-purple-500 disabled:bg-slate-800 disabled:text-slate-500 transition-all active:scale-95 uppercase text-sm"
                >
                  {isLoading ? (
                    <span className="flex items-center justify-center gap-2">
                      <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
                      Analizando Estructura...
                    </span>
                  ) : "Ejecutar Docling"}
                </button>
                {error && <p className="mt-4 text-xs text-red-400 bg-red-950/50 p-3 rounded-lg border border-red-900/50">{error}</p>}
            </div>

            {/* Tarjeta de Explicación */}
            <div className="bg-slate-900/50 border border-slate-800 p-6 rounded-2xl text-xs text-slate-400 space-y-3 leading-relaxed">
              <h3 className="font-bold text-slate-300 uppercase tracking-widest text-[10px]">¿Qué buscar en esta demo?</h3>
              <p>👉 <strong>Trazabilidad:</strong> Observa cómo cada <i>chunk</i> generado contiene metadatos de su origen (página, ruta del título, posición de la tabla).</p>
              <p>👉 <strong>Sin pérdida de contexto:</strong> A diferencia de LangChain estándar (RecursiveCharacterTextSplitter), un artículo legal no se cortará a la mitad si sobrepasa los N caracteres; Docling respetará el nodo semántico.</p>
            </div>
          </div>

          {/* COLUMNA DERECHA: OUTPUT DE INSPECCIÓN */}
          <div className="lg:col-span-8">
            <div className="bg-black border border-slate-800 rounded-2xl h-full min-h-[600px] flex flex-col overflow-hidden shadow-2xl">
              
              <div className="bg-slate-900 px-4 py-3 border-b border-slate-800 flex items-center justify-between">
                <div className="flex gap-2">
                  <div className="w-3 h-3 rounded-full bg-red-500/50"></div>
                  <div className="w-3 h-3 rounded-full bg-yellow-500/50"></div>
                  <div className="w-3 h-3 rounded-full bg-green-500/50"></div>
                </div>
                <span className="text-slate-500 text-[10px] font-mono tracking-widest uppercase">Inspector JSON de Chunks (Milvus Ready)</span>
              </div>

              <div className="p-0 flex-1 overflow-auto bg-[#0d1117] text-slate-300 font-mono text-xs custom-scrollbar relative">
                {!result && !isLoading && (
                  <div className="absolute inset-0 flex flex-col items-center justify-center opacity-30">
                    <svg className="w-16 h-16 mb-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4" /></svg>
                    <p className="tracking-widest uppercase">Esperando extracción AST...</p>
                  </div>
                )}
                
                {isLoading && (
                  <div className="absolute inset-0 flex flex-col items-center justify-center opacity-70">
                    <div className="w-16 h-16 border-4 border-purple-500/20 border-t-purple-500 rounded-full animate-spin"></div>
                    <p className="mt-6 tracking-widest uppercase text-purple-400 animate-pulse text-[10px]">DocLayNet model processing...</p>
                  </div>
                )}

                {result && (
                  <div className="p-6 space-y-8">
                    
                    {/* Resumen */}
                    <div className="flex gap-4 mb-8">
                      <div className="bg-slate-900 border border-slate-800 rounded-lg p-4 flex-1">
                         <div className="text-[10px] text-slate-500 uppercase tracking-widest mb-1">Archivo</div>
                         <div className="font-bold text-white text-sm truncate">{result.file_name}</div>
                      </div>
                      <div className="bg-purple-900/20 border border-purple-800/50 rounded-lg p-4 flex-1">
                         <div className="text-[10px] text-purple-400 uppercase tracking-widest mb-1">Chunks Generados</div>
                         <div className="font-black text-purple-300 text-2xl leading-none">{result.total_chunks}</div>
                      </div>
                    </div>

                    {/* Previo Markdown */}
                    <div>
                      <div className="text-[10px] font-bold text-slate-500 uppercase tracking-widest border-b border-slate-800 pb-2 mb-4">Exportación Markdown Raw</div>
                      <pre className="text-[10px] text-emerald-400/70 whitespace-pre-wrap leading-relaxed">{result.markdown_preview}</pre>
                    </div>

                    {/* Array de Chunks */}
                    <div>
                      <div className="text-[10px] font-bold text-slate-500 uppercase tracking-widest border-b border-slate-800 pb-2 mb-4 flex justify-between items-center">
                        <span>Chunks vectorizables (Top 100)</span>
                        <span className="text-purple-400">List&lt;DoclingChunk&gt;</span>
                      </div>
                      
                      <div className="space-y-4">
                        {result.chunks.map((chunk: any, i: number) => (
                          <div key={i} className="bg-[#161b22] border border-slate-800 rounded p-4 hover:border-purple-500/50 transition-colors group relative">
                            <div className="absolute top-0 right-0 bg-slate-800 px-2 py-1 text-[8px] rounded-bl text-slate-400 font-bold">
                              INDEX: {i}
                            </div>
                            
                            <div className="mb-3">
                              <span className="text-blue-400 font-bold mr-2">"text":</span>
                              <span className="text-amber-300 whitespace-pre-wrap break-words">{JSON.stringify(chunk.text).slice(1, -1)}</span>
                            </div>
                            
                            <div className="mt-4 pt-3 border-t border-slate-800/50">
                              <span className="text-blue-400 font-bold mr-2">"metadata":</span>
                              <pre className="text-slate-500 mt-2 bg-black/50 p-2 rounded overflow-x-auto">
                                {JSON.stringify(chunk.metadata, null, 2)}
                              </pre>
                            </div>
                          </div>
                        ))}
                      </div>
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
