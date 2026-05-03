"use client";

import React, { useState, useEffect, useRef } from "react";

// --- Tipos de datos ---
interface ChatMessage {
  role: "system" | "user" | "ai";
  content: string;
}

interface Citation {
  doc_id: string;
  doc_type: string;
  page_start: number;
  page_end: number;
  chunk_id: string;
  quote: string;
}

interface Fact {
  id: string;
  type: string;
  value: string;
  citations: Citation[];
}

interface ChecklistItem {
  requirement_id: string;
  critical: boolean;
  status: "cumple" | "no_cumple" | "falta_evidencia";
  rationale: string;
  citations: Citation[];
  missing: string[];
}

export default function ComercialDashboard() {
  const [files, setFiles] = useState<{file: File; url: string}[]>([]);
  const [activeIndex, setActiveIndex] = useState(0);
  const [clientId, setClientId] = useState(() => Math.random().toString(36).substring(7));

  const [isProcessing, setIsProcessing] = useState(false);
  const [processingIndex, setProcessingIndex] = useState(0);
  const [statusText, setStatusText] = useState("Esperando documento...");
  const [allResults, setAllResults] = useState<{name: string; data: any}[]>([]);
  const [analysis, setAnalysis] = useState<any>(null);

  // Página actualmente visible en el visor del PDF (1-indexed).
  // Cambiar este valor reescribe el iframe src con #page=N para que
  // el visor nativo del navegador navegue a esa página.
  const [currentPage, setCurrentPage] = useState<number>(1);
  const iframeRef = useRef<HTMLIFrameElement>(null);

  // Cita activa (resaltada visualmente)
  const [activeCitation, setActiveCitation] = useState<string | null>(null);

  // Chat para Human in the Loop
  const [chat, setChat] = useState<ChatMessage[]>([]);
  const [chatInput, setChatInput] = useState("");
  const [needsHuman, setNeedsHuman] = useState(false);

  const apiUrl = typeof window !== "undefined" ? `${window.location.protocol}//${window.location.hostname}:18005` : "http://localhost:18005";

  /**
   * Navega el visor del PDF a una página específica.
   * Usa el fragment #page=N que soporta el visor nativo de Chrome/Firefox/Safari.
   * Adicionalmente actualiza el estado para resaltar la cita en el panel derecho.
   */
  const goToPage = (page: number, citationKey: string | null = null) => {
    if (!page || page < 1) return;
    setCurrentPage(page);
    setActiveCitation(citationKey);
    // No hace falta tocar el iframe imperativamente — re-render con src actualizado lo hace.
  };

  useEffect(() => {
    if (isProcessing) {
      const eventSource = new EventSource(`${apiUrl}/stream/${clientId}`);

      eventSource.addEventListener("progress", (e: any) => {
        const data = JSON.parse(e.data);
        setStatusText(data.message);
      });

      eventSource.addEventListener("final_result", (e: any) => {
        const data = JSON.parse(e.data);
        setAnalysis(data);
        const fileName = files[processingIndex]?.file.name || "doc";
        setAllResults((prev) => [...prev, { name: fileName, data }]);
        setIsProcessing(false);
        setStatusText("Análisis completado");
        // Reset del visor a página 1 al terminar
        setCurrentPage(1);
        setActiveCitation(null);

        if (data.abstain) {
          setNeedsHuman(true);
          setChat([{
            role: "ai",
            content: `Estimado operador, el sistema neurosimbólico ha bloqueado la generación del borrador. Faltan los siguientes elementos críticos: ${data.abstain.missing.join(', ')}. ¿Desea proporcionar esta información manualmente o adjuntar un anexo?`
          }]);
        }
        eventSource.close();
      });

      eventSource.addEventListener("error", (e: any) => {
        try {
          const data = JSON.parse(e.data);
          if (data.stage === "ERROR") {
            setStatusText("Análisis abortado por Motor de Seguridad.");
            const errorResult = {
              module_detected: "ERROR DE VALIDACIÓN",
              facts: [],
              checklist: [],
              legal_references: [],
              abstain: {
                reason: "El motor neurosimbólico ha bloqueado la respuesta de la IA por inconsistencias graves o invención de datos sin citas (Violación de Trazabilidad).",
                missing: [data.message]
              },
              decision: null
            };
            setAnalysis(errorResult);
            const fileName = files[processingIndex]?.file.name || "doc";
            setAllResults((prev) => [...prev, { name: fileName, data: errorResult }]);
            setIsProcessing(false);
            eventSource.close();
          }
        } catch (err) {}
      });

      eventSource.onerror = () => {
        eventSource.close();
        setIsProcessing(false);
        setStatusText("Error en la conexión con el servidor IA");
      };

      return () => eventSource.close();
    }
  }, [isProcessing, clientId]);

  // Process next file automatically when one completes
  useEffect(() => {
    if (!isProcessing && files.length > 0 && processingIndex < files.length - 1 && allResults.length === processingIndex + 1) {
      const nextIndex = processingIndex + 1;
      setProcessingIndex(nextIndex);
      processFileAtIndex(nextIndex);
    }
  }, [isProcessing, allResults.length]);

  const processFileAtIndex = async (index: number) => {
    const newClientId = Math.random().toString(36).substring(7);
    setClientId(newClientId);
    setAnalysis(null);
    setChat([]);
    setNeedsHuman(false);
    setActiveIndex(index);
    setCurrentPage(1);
    setActiveCitation(null);
    setStatusText(`Cargando documento ${index + 1}/${files.length}...`);

    const formData = new FormData();
    formData.append("file", files[index].file);

    try {
      const res = await fetch(`${apiUrl}/analyze/${newClientId}`, {
        method: "POST",
        body: formData,
      });
      if (!res.ok) {
        setStatusText("Error al iniciar el análisis");
      } else {
        setIsProcessing(true);
      }
    } catch (err) {
      setStatusText("Error de red");
    }
  };

  const handleUpload = async (selectedFiles: FileList | null) => {
    if (!selectedFiles || selectedFiles.length === 0) return;
    const validFiles = Array.from(selectedFiles)
      .filter(f => f.name.endsWith(".pdf") || f.name.endsWith(".md"))
      .map(f => ({ file: f, url: URL.createObjectURL(f) }));
    if (validFiles.length === 0) return;

    setFiles(validFiles);
    setAllResults([]);
    setActiveIndex(0);
    setProcessingIndex(0);
    processFirstFile(validFiles);
  };

  const processFirstFile = async (fileList: {file: File; url: string}[]) => {
    const newClientId = Math.random().toString(36).substring(7);
    setClientId(newClientId);
    setAnalysis(null);
    setChat([]);
    setNeedsHuman(false);
    setCurrentPage(1);
    setActiveCitation(null);
    setStatusText("Cargando documento seguro...");

    const formData = new FormData();
    formData.append("file", fileList[0].file);

    try {
      const res = await fetch(`${apiUrl}/analyze/${newClientId}`, {
        method: "POST",
        body: formData,
      });
      if (!res.ok) {
        setStatusText("Error al iniciar el análisis");
      } else {
        setIsProcessing(true);
      }
    } catch (err) {
      setStatusText("Error de red");
    }
  };

  const selectDocument = (index: number) => {
    setActiveIndex(index);
    setCurrentPage(1);
    setActiveCitation(null);
    if (allResults[index]) {
      setAnalysis(allResults[index].data);
      if (allResults[index].data.abstain) {
        setNeedsHuman(true);
        setChat([{
          role: "ai",
          content: `Estimado operador, el sistema neurosimbólico ha bloqueado la generación del borrador. Faltan los siguientes elementos críticos: ${allResults[index].data.abstain.missing.join(', ')}.`
        }]);
      } else {
        setNeedsHuman(false);
        setChat([]);
      }
    }
  };

  const sendChatMessage = () => {
    // HITL interactivo requiere LangGraph activo (planificado, no productivo).
    // Por ahora solo se registra el mensaje del operador sin procesar.
    if (!chatInput.trim()) return;
    setChat([...chat,
      { role: "user", content: chatInput },
      { role: "ai", content: "Mensaje registrado. La re-evaluación interactiva con LangGraph está planificada para una versión futura. Por ahora, suba un nuevo documento con la información adicional para re-analizar." }
    ]);
    setChatInput("");
  };

  // ============================================================
  // COMPONENTES AUXILIARES
  // ============================================================

  /** Botón clickeable de cita que navega al PDF a la página correspondiente. */
  const CitationChip = ({ citation, label }: { citation: Citation; label?: string }) => {
    const key = `${citation.chunk_id}-${citation.page_start}`;
    const isActive = activeCitation === key;
    return (
      <button
        onClick={() => goToPage(citation.page_start, key)}
        className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium transition-all ${
          isActive
            ? 'bg-blue-600 text-white shadow-md ring-2 ring-blue-300'
            : 'bg-blue-50 text-blue-700 hover:bg-blue-100 border border-blue-200'
        }`}
        title={`Ir a la página ${citation.page_start} del PDF`}
      >
        <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4"/>
        </svg>
        {label || `p. ${citation.page_start}`}
      </button>
    );
  };

  return (
    <main className="min-h-screen bg-slate-50 text-slate-800 font-sans flex flex-col">
      {/* HEADER */}
      <header className="bg-white border-b border-slate-200 px-8 py-4 flex justify-between items-center shadow-sm z-10">
        <div className="flex items-center gap-4">
          <div className="w-8 h-8 bg-blue-700 rounded flex items-center justify-center">
            <svg className="w-5 h-5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 6l3 1m0 0l-3 9a5.002 5.002 0 006.001 0M6 7l3 9M6 7l6-2m6 2l3-1m-3 1l-3 9a5.002 5.002 0 006.001 0M18 7l3 9m-3-9l-6-2m0-2v2m0 16V5m0 16H9m3 0h3" /></svg>
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-800 tracking-tight">LexisAssist Ecuador</h1>
            <p className="text-[10px] text-slate-500 font-medium uppercase tracking-widest">IA de Apoyo Judicial</p>
          </div>
        </div>
        <div className="flex items-center gap-6 text-sm">
          <div className="flex items-center gap-2">
            <span className={`w-2 h-2 rounded-full ${isProcessing ? 'bg-amber-500 animate-pulse' : 'bg-green-500'}`}></span>
            <span className="font-medium text-slate-600">{statusText}</span>
          </div>
          <div className="h-6 w-px bg-slate-200"></div>
          <span className="text-slate-500">Juzgado Civil 04 - Quito</span>
          <div className="w-8 h-8 bg-slate-200 rounded-full border border-slate-300"></div>
        </div>
      </header>

      {/* CONTENIDO PRINCIPAL: SPLIT-PANEL CON NAVEGACIÓN INTEROPERABLE */}
      <div className="flex-1 flex overflow-hidden">

        {/* PANEL IZQUIERDO: VISOR DE DOCUMENTO CON NAVEGACIÓN POR PÁGINA */}
        <div className="w-1/2 bg-slate-200/50 border-r border-slate-200 flex flex-col relative">
          {files.length === 0 ? (
            <div className="flex-1 flex flex-col items-center justify-center p-12">
              <input
                type="file"
                id="fileInputComercial"
                className="hidden"
                multiple
                accept=".pdf,.md"
                onChange={(e) => handleUpload(e.target.files)}
              />
              <div
                className="bg-white border-2 border-dashed border-blue-300 w-full max-w-md h-64 rounded-2xl flex flex-col items-center justify-center cursor-pointer hover:bg-blue-50 transition-colors shadow-sm"
                onDragOver={(e) => e.preventDefault()}
                onDrop={(e) => {
                  e.preventDefault();
                  handleUpload(e.dataTransfer.files);
                }}
                onClick={() => document.getElementById('fileInputComercial')?.click()}
              >
                <svg className="w-12 h-12 text-blue-500 mb-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 13h6m-3-3v6m5 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" /></svg>
                <p className="text-slate-700 font-medium">Click o arrastre expedientes aquí</p>
                <p className="text-xs text-slate-400 mt-2">Uno o varios PDFs (Max 50MB c/u)</p>
              </div>
            </div>
          ) : (
            <div className="flex-1 w-full h-full relative flex flex-col">
              {/* Tabs de documentos */}
              {files.length > 1 && (
                <div className="flex gap-1 p-2 bg-white border-b border-slate-200 overflow-x-auto">
                  {files.map((f, i) => (
                    <button
                      key={i}
                      onClick={() => selectDocument(i)}
                      className={`text-xs font-medium px-3 py-1.5 rounded-lg whitespace-nowrap transition-colors ${
                        activeIndex === i
                          ? 'bg-blue-600 text-white'
                          : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                      }`}
                    >
                      {f.file.name}
                      {allResults[i] && (
                        <span className={`ml-1.5 inline-block w-2 h-2 rounded-full ${allResults[i].data.decision ? 'bg-green-400' : 'bg-red-400'}`}></span>
                      )}
                    </button>
                  ))}
                </div>
              )}
              {/* Indicador de página actual / control de navegación */}
              <div className="bg-white px-3 py-2 border-b border-slate-200 flex items-center justify-between text-xs text-slate-600">
                <div className="flex items-center gap-2">
                  <span className="font-bold text-slate-700">{files[activeIndex]?.file.name}</span>
                  {activeCitation && (
                    <span className="text-blue-600 font-medium">— Página {currentPage} (cita activa)</span>
                  )}
                </div>
                <div className="flex items-center gap-1">
                  <button
                    onClick={() => goToPage(Math.max(1, currentPage - 1))}
                    className="px-2 py-0.5 rounded hover:bg-slate-100"
                    title="Página anterior"
                  >
                    ‹
                  </button>
                  <span className="text-slate-500">p. {currentPage}</span>
                  <button
                    onClick={() => goToPage(currentPage + 1)}
                    className="px-2 py-0.5 rounded hover:bg-slate-100"
                    title="Página siguiente"
                  >
                    ›
                  </button>
                </div>
              </div>
              <div className="flex-1 relative">
                <iframe
                  ref={iframeRef}
                  src={`${files[activeIndex]?.url}#page=${currentPage}`}
                  className="w-full h-full border-none bg-white"
                  title="Visor de Expediente"
                  key={`${files[activeIndex]?.url}-${currentPage}`}
                ></iframe>
              </div>
            </div>
          )}
        </div>

        {/* PANEL DERECHO: ANÁLISIS + INTEROPERABILIDAD CON PDF */}
        <div className="w-1/2 bg-white flex flex-col relative">

          {!analysis && !isProcessing && files.length === 0 && (
            <div className="flex-1 flex flex-col items-center justify-center text-slate-400">
              <svg className="w-20 h-20 mb-6 opacity-20" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" /></svg>
              <p className="text-lg">El análisis procesal aparecerá aquí</p>
            </div>
          )}

          {isProcessing && !analysis && (
            <div className="flex-1 flex flex-col items-center justify-center space-y-6">
              <div className="w-16 h-16 border-4 border-blue-100 border-t-blue-600 rounded-full animate-spin"></div>
              <div className="text-center">
                <p className="text-lg font-medium text-slate-700">Analizando demanda...</p>
                <p className="text-sm text-slate-500 animate-pulse mt-1">{statusText}</p>
              </div>
            </div>
          )}

          {/* RESULTADOS */}
          {analysis && (
            <div className="flex-1 overflow-y-auto p-8 space-y-8">

              {/* Encabezado del trámite */}
              <div>
                <p className="text-xs font-bold text-slate-500 uppercase tracking-widest">Trámite Detectado</p>
                <h2 className="text-2xl font-black text-slate-800 uppercase tracking-tight mt-1">
                  {analysis.module_detected}
                </h2>
                {analysis.meta && (
                  <p className="text-xs text-slate-400 mt-2">
                    Modelo: <span className="font-mono">{analysis.meta.model_versions?.llm}</span>
                    {' · '}
                    Citas verificadas: <span className="font-bold text-slate-600">{analysis.meta.citations_fully_verified}/{analysis.meta.citations_total}</span>
                    {' · '}
                    Latencia LLM: <span>{analysis.meta.model_versions?.llm_latency_s ?? '—'}s</span>
                  </p>
                )}
              </div>

              {/* HECHOS EXTRAÍDOS */}
              {analysis.facts && analysis.facts.length > 0 && (
                <div>
                  <h3 className="text-sm font-bold text-slate-500 uppercase tracking-widest mb-3">
                    Hechos comprobables ({analysis.facts.length})
                  </h3>
                  <div className="space-y-2">
                    {analysis.facts.map((fact: Fact) => (
                      <div key={fact.id} className="bg-slate-50 border border-slate-200 rounded-lg p-3">
                        <div className="flex items-start justify-between gap-3">
                          <div className="flex-1 min-w-0">
                            <p className="text-xs font-bold uppercase tracking-wider text-slate-400">{fact.type}</p>
                            <p className="text-sm text-slate-800 mt-0.5 break-words">{fact.value}</p>
                          </div>
                          <div className="flex flex-wrap gap-1">
                            {fact.citations.map((c, j) => (
                              <CitationChip key={j} citation={c} />
                            ))}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* CHECKLIST */}
              <div>
                <h3 className="text-sm font-bold text-slate-500 uppercase tracking-widest mb-3">
                  Validación de Procedibilidad ({analysis.checklist.length})
                </h3>
                <div className="grid grid-cols-1 gap-3">
                  {analysis.checklist.map((item: ChecklistItem, i: number) => (
                    <div key={i} className={`p-4 rounded-xl border flex items-start gap-4 ${
                      item.status === 'cumple' ? 'bg-green-50 border-green-200'
                      : item.status === 'falta_evidencia' ? 'bg-red-50 border-red-200'
                      : 'bg-amber-50 border-amber-200'
                    }`}>
                      <div className={`mt-0.5 w-5 h-5 rounded-full flex items-center justify-center text-white text-xs font-bold flex-shrink-0 ${
                        item.status === 'cumple' ? 'bg-green-500'
                        : item.status === 'falta_evidencia' ? 'bg-red-500'
                        : 'bg-amber-500'
                      }`}>
                        {item.status === 'cumple' ? '✓' : item.status === 'no_cumple' ? '✕' : '!'}
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 flex-wrap">
                          <p className="font-bold text-slate-700">
                            {item.requirement_id.replace(/^req_/i, 'Requisito ')}
                          </p>
                          {item.critical && (
                            <span className="text-[9px] font-bold bg-slate-700 text-white px-1.5 py-0.5 rounded uppercase tracking-wider">
                              crítico
                            </span>
                          )}
                        </div>
                        <p className="text-sm text-slate-600 mt-1">{item.rationale}</p>
                        {item.citations && item.citations.length > 0 && (
                          <div className="mt-2 flex flex-wrap gap-1">
                            {item.citations.map((c, j) => (
                              <CitationChip key={j} citation={c} />
                            ))}
                          </div>
                        )}
                        {item.missing && item.missing.length > 0 && (
                          <div className="mt-2 text-xs text-slate-500">
                            <span className="font-bold">Falta:</span> {item.missing.join(', ')}
                          </div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* MARCO JURÍDICO APLICADO */}
              {analysis.legal_references && analysis.legal_references.length > 0 && (
                <div>
                  <h3 className="text-sm font-bold text-slate-500 uppercase tracking-widest mb-3">
                    Marco jurídico aplicado ({analysis.legal_references.length} chunks recuperados)
                  </h3>
                  <div className="space-y-2">
                    {analysis.legal_references.map((ref: any, i: number) => (
                      <div key={i} className="bg-amber-50/50 border border-amber-200 rounded-lg p-3 text-sm">
                        <div className="flex items-center gap-2 mb-1">
                          <span className="text-[10px] font-bold uppercase tracking-wider bg-amber-600 text-white px-1.5 py-0.5 rounded">
                            {ref.doc_type || 'norma'}
                          </span>
                          <span className="text-xs text-slate-500">score: {(ref.score || 0).toFixed(3)}</span>
                          <span className="text-xs text-slate-400 ml-auto font-mono">{ref.chunk_id?.slice(0, 16)}…</span>
                        </div>
                        <p className="text-slate-700 leading-relaxed">{ref.text?.slice(0, 250)}{ref.text?.length > 250 ? '…' : ''}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* RAZONAMIENTO */}
              {analysis.reasoning_summary && (
                <div>
                  <h3 className="text-sm font-bold text-slate-500 uppercase tracking-widest mb-3">
                    Razonamiento jurídico
                  </h3>
                  <div className="bg-slate-50 border border-slate-200 rounded-lg p-4 text-sm leading-relaxed text-slate-700 whitespace-pre-wrap">
                    {analysis.reasoning_summary}
                  </div>
                </div>
              )}

              {/* DECISIÓN */}
              {analysis.decision && (
                <div className="bg-slate-800 text-white p-8 rounded-2xl shadow-xl relative overflow-hidden">
                  <div className="absolute top-0 right-0 w-32 h-32 bg-blue-500 rounded-full blur-3xl opacity-20 -mr-10 -mt-10"></div>
                  <h3 className="text-xs font-bold uppercase tracking-widest text-blue-300 mb-4 flex items-center gap-2">
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4H7m14 0a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
                    Borrador de Providencia · {analysis.decision.outcome}
                  </h3>
                  <p className="text-lg leading-relaxed font-serif relative z-10">
                    {analysis.decision.rationale}
                  </p>
                  {analysis.decision.citations && analysis.decision.citations.length > 0 && (
                    <div className="mt-4 flex flex-wrap gap-2 relative z-10">
                      {analysis.decision.citations.map((c: Citation, j: number) => (
                        <button
                          key={j}
                          onClick={() => goToPage(c.page_start, `decision-${c.chunk_id}-${c.page_start}`)}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium bg-white/15 hover:bg-white/25 text-white transition-colors"
                        >
                          <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2"/>
                          </svg>
                          Cita en p. {c.page_start}
                        </button>
                      ))}
                    </div>
                  )}
                  <button className="mt-6 bg-white text-slate-900 px-6 py-2 rounded-lg font-bold text-sm hover:bg-slate-100 transition-colors shadow-sm">
                    Exportar a Microsoft Word
                  </button>
                </div>
              )}

              {/* ABSTENCIÓN */}
              {analysis.abstain && (
                <div className="bg-red-50 border-2 border-red-200 p-6 rounded-2xl">
                  <h3 className="text-xs font-bold uppercase tracking-widest text-red-700 mb-3 flex items-center gap-2">
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
                    </svg>
                    Abstención del sistema
                  </h3>
                  <p className="text-sm text-red-900 mb-3">{analysis.abstain.reason}</p>
                  {analysis.abstain.missing && analysis.abstain.missing.length > 0 && (
                    <div className="bg-white/60 rounded-lg p-3">
                      <p className="text-xs font-bold uppercase tracking-wider text-red-600 mb-1">Información requerida:</p>
                      <ul className="list-disc list-inside text-sm text-red-900 space-y-0.5">
                        {analysis.abstain.missing.map((m: string, i: number) => <li key={i}>{m}</li>)}
                      </ul>
                    </div>
                  )}
                </div>
              )}

              {/* LIMITACIONES */}
              {analysis.limitations && analysis.limitations.length > 0 && (
                <div className="text-xs text-slate-500 border-t border-slate-100 pt-4">
                  <p className="font-bold uppercase tracking-wider text-slate-400 mb-2">Limitaciones reconocidas</p>
                  <ul className="space-y-1 list-disc list-inside">
                    {analysis.limitations.map((l: string, i: number) => <li key={i}>{l}</li>)}
                  </ul>
                </div>
              )}
            </div>
          )}

          {/* CHAT HITL (placeholder - LangGraph activo es trabajo futuro) */}
          {needsHuman && (
            <div className="relative mt-8 mb-4 mx-0 bg-white border border-slate-200 shadow-2xl rounded-2xl overflow-hidden flex flex-col max-h-96 animate-in slide-in-from-bottom-8">
              <div className="bg-slate-600 text-white px-4 py-3 text-sm font-bold flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-amber-400"></span>
                Revisión de Vacíos (Solo lectura — HITL interactivo planificado)
              </div>

              <div className="p-4 flex-1 overflow-y-auto space-y-4 bg-slate-50">
                {chat.map((msg, i) => (
                  <div key={i} className={`flex ${msg.role === 'ai' ? 'justify-start' : 'justify-end'}`}>
                    <div className={`max-w-[85%] p-3 rounded-2xl text-sm ${
                      msg.role === 'ai'
                        ? 'bg-white border border-slate-200 text-slate-700 rounded-tl-none'
                        : 'bg-blue-600 text-white rounded-tr-none'
                    }`}>
                      {msg.content}
                    </div>
                  </div>
                ))}
              </div>

              <div className="p-3 bg-white border-t border-slate-200 flex gap-2">
                <input
                  type="text"
                  value={chatInput}
                  onChange={(e) => setChatInput(e.target.value)}
                  onKeyPress={(e) => e.key === 'Enter' && sendChatMessage()}
                  placeholder="Proporcione la información faltante al Agente..."
                  className="flex-1 bg-slate-100 border border-slate-200 rounded-lg px-4 py-2 text-sm focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
                />
                <button
                  onClick={sendChatMessage}
                  className="bg-blue-700 text-white p-2 rounded-lg hover:bg-blue-800 transition-colors"
                >
                  <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" /></svg>
                </button>
              </div>
            </div>
          )}

        </div>
      </div>
    </main>
  );
}
