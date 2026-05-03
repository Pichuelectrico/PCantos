"use client";

import React, { useState, useEffect } from "react";

// --- Tipos de datos ---
interface LegalEvent {
  stage: string;
  message: string;
  time: string;
}

export default function ArchitectureDashboard() {
  const [files, setFiles] = useState<File[]>([]);
  const [currentFileIndex, setCurrentFileIndex] = useState(0);
  const [clientId, setClientId] = useState(() => Math.random().toString(36).substring(7));
  const [events, setEvents] = useState<LegalEvent[]>([]);
  const [analysis, setAnalysis] = useState<any>(null);
  const [allResults, setAllResults] = useState<{name: string; data: any}[]>([]);
  const [isProcessing, setIsProcessing] = useState(false);
  const [currentStage, setCurrentStage] = useState<string>("IDLE");

  const apiUrl = typeof window !== "undefined" ? `${window.location.protocol}//${window.location.hostname}:18005` : "http://localhost:18005";

  useEffect(() => {
    if (isProcessing) {
      const eventSource = new EventSource(`${apiUrl}/stream/${clientId}`);

      eventSource.addEventListener("progress", (e: any) => {
        const data = JSON.parse(e.data);
        setEvents((prev) => [...prev, data]);
        setCurrentStage(data.stage);
      });

      eventSource.addEventListener("final_result", (e: any) => {
        const data = JSON.parse(e.data);
        setAnalysis(data);
        setAllResults((prev) => [...prev, { name: files[currentFileIndex]?.name || "doc", data }]);
        setCurrentStage("COMPLETE");
        setIsProcessing(false);
      });

      eventSource.onerror = () => {
        eventSource.close();
        setIsProcessing(false);
        setCurrentStage("ERROR");
      };

      return () => eventSource.close();
    }
  }, [isProcessing, clientId]);

  // When a file finishes, process the next one automatically
  useEffect(() => {
    if (currentStage === "COMPLETE" && currentFileIndex < files.length - 1) {
      const nextIndex = currentFileIndex + 1;
      setCurrentFileIndex(nextIndex);
      processFile(files[nextIndex], nextIndex);
    }
  }, [currentStage]);

  const processFile = async (file: File, index: number) => {
    const newClientId = Math.random().toString(36).substring(7);
    setClientId(newClientId);
    setEvents([]);
    setAnalysis(null);
    setCurrentStage("UPLOADING");

    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch(`${apiUrl}/analyze/${newClientId}`, {
        method: "POST",
        body: formData,
      });
      if (res.ok) {
        setIsProcessing(true);
      } else {
        setCurrentStage("ERROR");
      }
    } catch (err) {
      setCurrentStage("ERROR");
    }
  };

  const handleUpload = async () => {
    if (files.length === 0) return;
    setAllResults([]);
    setCurrentFileIndex(0);
    processFile(files[0], 0);
  };

  const addFiles = (newFiles: FileList | null) => {
    if (!newFiles) return;
    const pdfs = Array.from(newFiles).filter(f => f.name.endsWith(".pdf") || f.name.endsWith(".md"));
    setFiles((prev) => [...prev, ...pdfs]);
  };

  // Helper para estado de nodos
  const getNodeStatus = (targetStage: string) => {
    const stages = ["IDLE", "UPLOADING", "INGESTA", "RETRIEVAL", "AGENTES", "GATING", "COMPLETE"];
    const currentIndex = stages.indexOf(currentStage);
    const targetIndex = stages.indexOf(targetStage);
    
    if (currentStage === "ERROR") return "border-red-500 bg-red-950/30 text-red-500";
    if (currentIndex > targetIndex) return "border-green-500 bg-green-950/30 text-green-400 shadow-[0_0_15px_rgba(34,197,94,0.3)]";
    if (currentIndex === targetIndex) return "border-blue-500 bg-blue-950/50 text-blue-400 animate-pulse shadow-[0_0_20px_rgba(59,130,246,0.5)]";
    return "border-slate-700 bg-slate-800/50 text-slate-500 opacity-50";
  };

  return (
    <main className="min-h-screen bg-[#0B1120] text-slate-200 font-sans selection:bg-blue-500/30 p-4 md:p-8">
      <div className="max-w-7xl mx-auto space-y-8">
        
        {/* HEADER ARQUITECTURA */}
        <header className="flex justify-between items-center border-b border-slate-800 pb-6">
          <div>
            <h1 className="text-3xl font-black tracking-tight text-white flex items-center gap-3">
              <div className="w-3 h-8 bg-blue-600 rounded-sm"></div>
              Pipeline RAG Juridico — Vista Tecnica
            </h1>
            <p className="text-slate-400 mt-2 font-mono text-sm ml-6 mb-4">
              OCR + Retrieval Hibrido + LLM con Citas Verificables + Gating Determinista
            </p>
            <div className="flex gap-3 ml-6">
               <a href="/sandbox/docling" className="text-[10px] font-bold uppercase tracking-widest bg-purple-600/20 text-purple-400 border border-purple-500/30 px-3 py-1.5 rounded hover:bg-purple-600/40 transition-colors">
                  Sandbox: OCR y Chunking
               </a>
               <a href="/sandbox/milvus" className="text-[10px] font-bold uppercase tracking-widest bg-emerald-600/20 text-emerald-400 border border-emerald-500/30 px-3 py-1.5 rounded hover:bg-emerald-600/40 transition-colors">
                  Sandbox: Busqueda Vectorial
               </a>
               <a href="/sandbox/gating" className="text-[10px] font-bold uppercase tracking-widest bg-amber-600/20 text-amber-400 border border-amber-500/30 px-3 py-1.5 rounded hover:bg-amber-600/40 transition-colors">
                  Sandbox: Motor de Gating
               </a>
               <a href="/juez" className="text-[10px] font-bold uppercase tracking-widest bg-blue-600/20 text-blue-400 border border-blue-500/30 px-3 py-1.5 rounded hover:bg-blue-600/40 transition-colors">
                  Vista Juez
               </a>
            </div>
          </div>
          <div className="bg-slate-900 border border-slate-700 p-3 rounded-lg text-right font-mono text-[10px]">
            <div className="text-slate-500">SESSION_ID</div>
            <div className="text-blue-400 font-bold">{clientId.toUpperCase()}</div>
          </div>
        </header>

        {/* TOP: MAPA DE ARQUITECTURA VISUAL (PIPELINE) */}
        <section className="bg-slate-900 border border-slate-800 rounded-2xl p-6 relative overflow-hidden">
          <h2 className="text-xs font-black uppercase tracking-[0.2em] text-slate-500 mb-8 ml-2">Pipeline en Vivo — Progreso del Analisis</h2>

          <div className="flex flex-col md:flex-row items-center justify-between relative z-10 gap-4">

            {/* Nodo 1: Input */}
            <div className={`flex flex-col items-center p-4 rounded-xl border-2 transition-all duration-500 w-full md:w-48 ${getNodeStatus('UPLOADING')}`}>
              <div className="text-[10px] font-black uppercase tracking-widest mb-2 opacity-70">Entrada</div>
              <svg className="w-8 h-8 mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" /></svg>
              <div className="font-bold text-sm">Documento PDF</div>
              <div className="text-[9px] mt-1 opacity-60">Expediente judicial</div>
            </div>

            <div className={`hidden md:block w-12 h-0.5 ${["INGESTA", "RETRIEVAL", "AGENTES", "GATING", "COMPLETE"].includes(currentStage) ? 'bg-blue-500' : 'bg-slate-700'}`}></div>

            {/* Nodo 2: OCR + Chunking */}
            <div className={`flex flex-col items-center p-4 rounded-xl border-2 transition-all duration-500 w-full md:w-48 ${getNodeStatus('INGESTA')}`}>
              <div className="text-[10px] font-black uppercase tracking-widest mb-2 opacity-70">Ingesta</div>
              <svg className="w-8 h-8 mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M4 7v10c0 2.21 3.582 4 8 4s8-1.79 8-4V7M4 7c0 2.21 3.582 4 8 4s8-1.79 8-4M4 7c0-2.21 3.582-4 8-4s8 1.79 8 4m0 5c0 2.21-3.582 4-8 4s-8-1.79-8-4" /></svg>
              <div className="font-bold text-sm">PaddleOCR + Chunking</div>
              <div className="text-[9px] mt-1 opacity-60">OCR 300 DPI por pagina, fragmentos de 800 chars</div>
            </div>

            <div className={`hidden md:block w-12 h-0.5 ${["RETRIEVAL", "AGENTES", "GATING", "COMPLETE"].includes(currentStage) ? 'bg-blue-500' : 'bg-slate-700'}`}></div>

            {/* Nodo 3: Retrieval */}
            <div className={`flex flex-col items-center p-4 rounded-xl border-2 transition-all duration-500 w-full md:w-48 ${getNodeStatus('RETRIEVAL')}`}>
              <div className="text-[10px] font-black uppercase tracking-widest mb-2 opacity-70">Retrieval Dual</div>
              <svg className="w-8 h-8 mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z" /></svg>
              <div className="font-bold text-sm">Milvus + BM25 + RRF</div>
              <div className="text-[9px] mt-1 opacity-60">Caso (dense+BM25) + Referencia juridica</div>
            </div>

            <div className={`hidden md:block w-12 h-0.5 ${["AGENTES", "GATING", "COMPLETE"].includes(currentStage) ? 'bg-blue-500' : 'bg-slate-700'}`}></div>

            {/* Nodo 4: LLM + Gating */}
            <div className={`flex flex-col items-center p-4 rounded-xl border-2 transition-all duration-500 w-full md:w-48 ${getNodeStatus('AGENTES') === getNodeStatus('GATING') ? getNodeStatus('AGENTES') : getNodeStatus('GATING')}`}>
              <div className="text-[10px] font-black uppercase tracking-widest mb-2 opacity-70">LLM + Verificacion</div>
              <svg className="w-8 h-8 mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" /></svg>
              <div className="font-bold text-sm">GPT + Gating (G1-G5)</div>
              <div className="text-[9px] mt-1 opacity-60">Citas verificadas + reglas de abstencion</div>
            </div>

          </div>
        </section>

        {/* BOTTOM: 2 COLUMNAS (INTERACCIÓN Y AUDITORÍA) */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
          
          {/* Columna Izquierda: Input y Terminal */}
          <div className="lg:col-span-4 space-y-6">
            
            {/* Caja de subida */}
            <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl">
               <input
                  type="file"
                  id="fileInput"
                  className="hidden"
                  multiple
                  accept=".pdf,.md"
                  onChange={(e) => addFiles(e.target.files)}
               />
               <div
                  className={`border-2 border-dashed rounded-xl p-8 text-center transition-all cursor-pointer ${files.length > 0 ? 'border-blue-500 bg-blue-900/10' : 'border-slate-700 hover:border-slate-500 hover:bg-slate-800/50'}`}
                  onClick={() => document.getElementById('fileInput')?.click()}
                  onDragOver={(e) => e.preventDefault()}
                  onDrop={(e) => {
                    e.preventDefault();
                    addFiles(e.dataTransfer.files);
                  }}
                >
                  <div className="mb-4 flex justify-center text-slate-500">
                    <svg className="w-10 h-10" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" /></svg>
                  </div>
                  {files.length === 0 ? (
                    <p className="text-sm font-medium text-slate-400">Click o arrastra PDFs aqui (uno o varios)</p>
                  ) : (
                    <div className="space-y-1">
                      {files.map((f, i) => (
                        <p key={i} className="text-sm font-medium text-blue-400">{f.name}</p>
                      ))}
                    </div>
                  )}
                </div>
                {files.length > 0 && !isProcessing && (
                  <button
                    onClick={(e) => { e.stopPropagation(); setFiles([]); }}
                    className="w-full mt-2 text-xs text-slate-500 hover:text-red-400 transition-colors"
                  >
                    Limpiar seleccion
                  </button>
                )}
                <button
                  onClick={handleUpload}
                  disabled={files.length === 0 || isProcessing}
                  className="w-full mt-4 bg-blue-600 text-white py-3 rounded-xl font-bold tracking-wide hover:bg-blue-500 disabled:bg-slate-800 disabled:text-slate-500 transition-all shadow-[0_0_20px_rgba(37,99,235,0.2)] active:scale-95 uppercase text-sm"
                >
                  {isProcessing ? `Procesando ${currentFileIndex + 1}/${files.length}...` : files.length > 1 ? `Procesar ${files.length} Documentos` : "Procesar Documento"}
                </button>
            </div>

            {/* Terminal Live */}
            <div className="bg-black border border-slate-800 rounded-2xl overflow-hidden shadow-2xl">
              <div className="bg-slate-900 px-4 py-2 border-b border-slate-800 flex items-center gap-2">
                <div className="w-3 h-3 rounded-full bg-red-500"></div>
                <div className="w-3 h-3 rounded-full bg-yellow-500"></div>
                <div className="w-3 h-3 rounded-full bg-green-500"></div>
                <span className="text-slate-500 text-[10px] font-mono ml-2">eventos del servidor (SSE en tiempo real)</span>
              </div>
              <div className="p-4 font-mono text-[10px] h-64 overflow-y-auto text-slate-300 space-y-2">
                <div className="text-slate-600">backend@legal-rag:~$ esperando documento...</div>
                {events.map((ev, i) => (
                  <div key={i} className="animate-in fade-in slide-in-from-bottom-2">
                    <span className="text-emerald-500">{ev.time.split('T')[1].substring(0,8)}</span> 
                    <span className="text-blue-400 mx-2">[{ev.stage}]</span> 
                    {ev.message}
                  </div>
                ))}
                {currentStage === "ERROR" && <div className="text-red-500">ERROR: Pipeline interrumpido.</div>}
                {isProcessing && <div className="animate-pulse text-slate-500">_</div>}
              </div>
            </div>
          </div>

          {/* Columna Derecha: El Output (Contratos Pydantic) */}
          <div className="lg:col-span-8">
            {allResults.length > 1 && (
              <div className="flex gap-2 mb-4 flex-wrap">
                {allResults.map((r, i) => (
                  <button
                    key={i}
                    onClick={() => setAnalysis(r.data)}
                    className={`text-xs font-mono px-3 py-1.5 rounded border transition-colors ${
                      analysis === r.data
                        ? 'bg-blue-600 border-blue-500 text-white'
                        : 'bg-slate-800 border-slate-700 text-slate-400 hover:border-slate-500'
                    }`}
                  >
                    {r.name}
                  </button>
                ))}
              </div>
            )}
            <div className="bg-slate-900 border border-slate-800 rounded-2xl min-h-full p-8 relative">
              
              {!analysis && !isProcessing && (
                <div className="absolute inset-0 flex flex-col items-center justify-center opacity-20">
                  <svg className="w-24 h-24 mb-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={0.5} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 002-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" /></svg>
                  <p className="font-mono text-sm tracking-widest uppercase">Sube un PDF para iniciar el analisis</p>
                </div>
              )}

              {isProcessing && !analysis && (
                 <div className="absolute inset-0 flex flex-col items-center justify-center">
                    <div className="w-12 h-12 border-4 border-blue-500/30 border-t-blue-500 rounded-full animate-spin"></div>
                    <p className="mt-4 font-mono text-blue-400 text-xs tracking-widest uppercase animate-pulse">Ejecutando pipeline: OCR, retrieval, LLM, gating...</p>
                 </div>
              )}

              {analysis && (
                <div className="space-y-8 animate-in fade-in duration-700 relative z-10">
                  
                  {/* Header de la decisión */}
                  <div className={`p-6 rounded-xl border-l-4 flex justify-between items-start bg-slate-950 shadow-inner ${analysis.decision ? 'border-green-500' : 'border-red-500'}`}>
                    <div>
                      <div className="text-[10px] font-mono text-slate-500 mb-2 uppercase">Tipo de tramite detectado</div>
                      <h2 className="text-3xl font-black uppercase text-white tracking-tight">{analysis.module_detected}</h2>
                    </div>
                    <div className={`px-4 py-2 rounded font-black text-xs uppercase tracking-widest ${analysis.decision ? 'bg-green-500/10 text-green-400 border border-green-500/20' : 'bg-red-500/10 text-red-400 border border-red-500/20'}`}>
                      {analysis.decision ? 'DECISIÓN AUTORIZADA' : 'GATING: ABSTENCIÓN FORZADA'}
                    </div>
                  </div>

                  {/* Tabla de Checklist */}
                  <div>
                    <h3 className="text-xs font-black uppercase text-slate-500 tracking-widest mb-4">Checklist de Requisitos Legales</h3>
                    <div className="border border-slate-700 rounded-xl overflow-hidden bg-slate-950">
                      <table className="w-full text-left">
                        <thead className="bg-slate-900 border-b border-slate-800 text-[10px] font-mono text-slate-400">
                          <tr>
                            <th className="p-4">Requisito Legal</th>
                            <th className="p-4">Estado</th>
                            <th className="p-4">Cita Textual del Documento (verificada)</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-800/50 text-sm">
                          {analysis.checklist.map((item: any, i: number) => (
                            <tr key={i} className="hover:bg-slate-800/20 transition-colors">
                              <td className="p-4 font-medium text-slate-300">
                                {item.requirement_id}
                                {item.critical && <span className="ml-2 text-[8px] bg-red-900/50 text-red-400 px-1.5 py-0.5 rounded border border-red-800/50">CRÍTICO</span>}
                              </td>
                              <td className="p-4">
                                <span className={`text-[10px] font-black px-2 py-1 rounded uppercase tracking-wider ${
                                  item.status === 'cumple' ? 'text-green-400 bg-green-900/30' : 
                                  item.status === 'no_cumple' ? 'text-red-400 bg-red-900/30' : 'text-amber-400 bg-amber-900/30'
                                }`}>
                                  {item.status.replace('_', ' ')}
                                </span>
                              </td>
                              <td className="p-4 text-xs">
                                {item.citations[0] ? (
                                  <div className="border-l-2 border-slate-600 pl-3 italic text-slate-400">
                                    "{item.citations[0].quote}"
                                    <div className="mt-1 text-[9px] font-mono text-blue-400 not-italic">
                                      Chunk ID: {item.citations[0].chunk_id} | Pag: {item.citations[0].page_start}
                                    </div>
                                  </div>
                                ) : (
                                  <span className="text-slate-600 italic">Sin evidencia encontrada en el documento</span>
                                )}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>

                  {/* Resultado Explicativo */}
                  <div className={`p-6 rounded-xl border ${analysis.decision ? 'bg-blue-950/30 border-blue-900/50' : 'bg-red-950/30 border-red-900/50'}`}>
                    <h3 className="text-xs font-black uppercase tracking-widest text-slate-500 mb-3">
                      {analysis.decision ? 'Resultado del Analisis' : 'Abstencion — Evidencia Insuficiente'}
                    </h3>
                    <p className="text-slate-300 leading-relaxed text-lg font-serif">
                      {analysis.decision ? analysis.decision.rationale : analysis.abstain.reason}
                    </p>
                    {analysis.abstain && (
                      <div className="mt-6 pt-4 border-t border-red-900/50">
                        <span className="text-[10px] text-red-400 font-mono uppercase">Datos faltantes en el expediente:</span>
                        <div className="flex gap-2 mt-2">
                          {analysis.abstain.missing.map((m: string, idx: number) => (
                            <span key={idx} className="bg-red-950 text-red-300 border border-red-900 px-3 py-1 rounded text-xs">
                              {m}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>

                  {/* Metadata de Auditoría */}
                  <div className="pt-4 border-t border-slate-800 space-y-2">
                    <h3 className="text-xs font-black uppercase text-slate-500 tracking-widest">Trazabilidad y Auditoria</h3>
                    <div className="grid grid-cols-2 gap-x-6 gap-y-1 text-[10px] font-mono text-slate-500">
                      <div>LLM: <span className="text-slate-400">{analysis.meta.model_versions?.llm || "—"}</span></div>
                      <div>Embeddings: <span className="text-slate-400">{analysis.meta.model_versions?.embed || "—"}</span></div>
                      <div>OCR: <span className="text-slate-400">{analysis.meta.model_versions?.ocr || "—"}</span></div>
                      <div>Chunks recuperados: <span className="text-slate-400">{analysis.meta.retrieval_k}</span></div>
                      <div>Citas verificadas: <span className="text-slate-400">{analysis.meta.citations_fully_verified}/{analysis.meta.citations_total}</span></div>
                      <div>Context Pack: <span className="text-slate-400">{analysis.context_pack_id}</span></div>
                      <div>Fecha: <span className="text-slate-400">{analysis.meta.created_at}</span></div>
                    </div>
                  </div>

                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
