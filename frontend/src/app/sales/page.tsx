"use client";

import React, { useState, useEffect, useRef } from 'react';
import ProtectedRoute from '@/components/shared/ProtectedRoute';
import { useAuth } from '@/context/AuthContext';
import { fetchAPI } from '@/lib/api';
import Logo from '@/components/shared/Logo';
import ThemeToggle from '@/components/shared/ThemeToggle';
import { Icons } from '@/components/shared/Icons';

interface Enterprise {
  id: number;
  name: string;
  website: string;
  sector: string;
  approximate_size: string;
  location: string;
  existing_crm_data: any;
}

interface VisitPreparation {
  id: number;
  enterprise: number;
  enterprise_details: Enterprise;
  hypothesis_to_verify: string;
  custom_pitch: string;
  key_questions: string;
  meeting_objective: string;
}

interface VisitReport {
  id: number;
  raw_transcript: string;
  executive_summary: string;
  confirmed_needs: string[];
  objections_raised: string[];
  actions_todo: string[];
  follow_up_email_draft: string;
}


type WorkflowStep = 'search' | 'brief' | 'visit' | 'report' | 'transmitted';

export default function SalesDashboard() {
  const { user, logout } = useAuth();
  
  const [step, setStep] = useState<WorkflowStep>('search');
  const [searchQuery, setSearchQuery] = useState('');
  const [enterprises, setEnterprises] = useState<Enterprise[]>([]);
  const [searching, setSearching] = useState(false);
  const [completedQuery, setCompletedQuery] = useState('');
  const [searchFailed, setSearchFailed] = useState(false);
  
  const [selectedEnterprise, setSelectedEnterprise] = useState<Enterprise | null>(null);
  const [visitPrep, setVisitPrep] = useState<VisitPreparation | null>(null);
  const [generatingBrief, setGeneratingBrief] = useState(false);
  
  // Visit recording state
  const [isRecording, setIsRecording] = useState(false);
  const [recordDuration, setRecordDuration] = useState(0);
  const [rawNotes, setRawNotes] = useState('');
  const timerRef = useRef<NodeJS.Timeout | null>(null);
  
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const [audioFilePath, setAudioFilePath] = useState<string>('');
  const [isProcessingAudio, setIsProcessingAudio] = useState(false);
  
  const [generatingReport, setGeneratingReport] = useState(false);
  const [visitReport, setVisitReport] = useState<VisitReport | null>(null);
  
  const [emailDraft, setEmailDraft] = useState('');
  const [transmitting, setTransmitting] = useState(false);
  const [createdDossierId, setCreatedDossierId] = useState<number | null>(null);

  const handleSearchChange = (value: string) => {
    setSearchQuery(value);
    setEnterprises([]);
    setCompletedQuery('');
    setSearchFailed(false);
    setSearching(Boolean(value.trim()));
  };

  // Auto-suggest on query change
  useEffect(() => {
    const query = searchQuery.trim();
    if (!query) return;

    let isCurrent = true;
    const delayDebounceFn = setTimeout(async () => {
      try {
        const data = await fetchAPI(`/api/sales/enterprises/search/?q=${encodeURIComponent(query)}`);
        if (!isCurrent) return;
        setEnterprises(data || []);
        setCompletedQuery(query);
      } catch (err) {
        if (!isCurrent) return;
        console.error("Erreur de recherche d'entreprises:", err);
        setSearchFailed(true);
      } finally {
        if (isCurrent) setSearching(false);
      }
    }, 400);

    // Une réponse tardive ne doit pas remplacer celle de la saisie en cours.
    return () => {
      isCurrent = false;
      clearTimeout(delayDebounceFn);
    };
  }, [searchQuery]);

  // Audio timer simulator
  useEffect(() => {
    if (isRecording) {
      timerRef.current = setInterval(() => {
        setRecordDuration(prev => prev + 1);
      }, 1000);
    } else {
      if (timerRef.current) clearInterval(timerRef.current);
      setRecordDuration(0);
    }
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [isRecording]);

  const handleSelectEnterprise = async (ent: Enterprise) => {
    setSelectedEnterprise(ent);
    setGeneratingBrief(true);
    setStep('brief');
    
    try {
      const prep = await fetchAPI('/api/sales/visit-preparations/', {
        method: 'POST',
        body: JSON.stringify({ enterprise: ent.id })
      });
      setVisitPrep(prep);
      
      // Update slides template with live generated brief data
      if (prep) {
        // Slide template logic removed
      }
    } catch (err) {
      console.error("Erreur de génération du brief:", err);
      alert("Impossible de générer le brief de visite.");
      setStep('search');
    } finally {
      setGeneratingBrief(false);
    }
  };

  const handleStartVisit = () => {
    if (visitPrep) {
      // Slide logic removed
    }
    setStep('visit');
    // If not recording in background, reset notes. If already recording, keep it running!
    if (!isRecording) {
      setRawNotes('');
    }
  };

  const handleStartRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      audioChunksRef.current = [];

      const mediaRecorder = new MediaRecorder(stream, { mimeType: 'audio/webm' });
      mediaRecorderRef.current = mediaRecorder;

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      mediaRecorder.onstop = async () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/webm' });
        if (audioBlob.size === 0) return;

        setIsProcessingAudio(true);
        try {
          const formData = new FormData();
          formData.append('audio', audioBlob, `recording_${Date.now()}.webm`);
          if (visitPrep?.id) {
            formData.append('preparation_id', visitPrep.id.toString());
          }

          const token = localStorage.getItem('token');
          const headers: HeadersInit = {};
          if (token) {
            headers['Authorization'] = `Token ${token}`;
          }

          const apiBaseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
          const response = await fetch(`${apiBaseUrl}/api/sales/voice-upload/`, {
            method: 'POST',
            headers,
            body: formData
          });

          if (!response.ok) {
            throw new Error("Erreur de téléchargement audio");
          }

          const data = await response.json();
          setAudioFilePath(data.audio_file_path);
          setRawNotes(prev => {
            const base = prev.trim() ? prev + "\n\n" : "";
            return base + data.transcript;
          });
        } catch (err) {
          console.error("Erreur de transcription audio:", err);
          setRawNotes(prev => {
            const base = prev.trim() ? prev + "\n\n" : "";
            return base + "[Transcription automatique indisponible. Veuillez saisir vos notes manuellement ci-dessous.]";
          });
        } finally {
          setIsProcessingAudio(false);
        }
      };

      mediaRecorder.start();
      setIsRecording(true);
    } catch (err) {
      console.error("Impossible d'accéder au microphone:", err);
      alert("Accès au microphone refusé ou non supporté.");
    }
  };

  const handleStopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
      if (streamRef.current) {
        streamRef.current.getTracks().forEach(track => track.stop());
      }
    }
  };

  const handleToggleRecording = () => {
    if (isRecording) {
      handleStopRecording();
    } else {
      handleStartRecording();
    }
  };

  const handleGenerateReport = async () => {
    if (!visitPrep || generatingReport) return;
    setGeneratingReport(true);
    
    try {
      const report = await fetchAPI('/api/sales/visit-reports/', {
        method: 'POST',
        body: JSON.stringify({
          preparation: visitPrep.id,
          raw_transcript: rawNotes,
          audio_file_path: audioFilePath
        })
      });
      setVisitReport(report);
      setEmailDraft(report.follow_up_email_draft);

      // Slide logic removed

      setStep('report');
    } catch (err) {
      console.error("Erreur de génération du rapport:", err);
      alert("Impossible de générer le rapport de visite.");
    } finally {
      setGeneratingReport(false);
    }
  };

  const handleTransmitToKam = async () => {
    if (!visitReport || transmitting) return;
    setTransmitting(true);
    
    try {
      await fetchAPI(`/api/sales/visit-reports/${visitReport.id}/`, {
        method: 'PATCH',
        body: JSON.stringify({
          follow_up_email_draft: emailDraft
        })
      });
      
      const res = await fetchAPI(`/api/sales/visit-reports/${visitReport.id}/transmit/`, {
        method: 'POST'
      });
      setCreatedDossierId(res.dossier_id);
      setStep('transmitted');
    } catch (err) {
      console.error("Erreur de transmission au KAM:", err);
      alert("Impossible de transmettre le dossier au KAM.");
    } finally {
      setTransmitting(false);
    }
  };

  const handleReset = () => {
    setStep('search');
    handleSearchChange('');
    setSelectedEnterprise(null);
    setVisitPrep(null);
    setVisitReport(null);
    setRawNotes('');
    setAudioFilePath('');
    setIsProcessingAudio(false);
    setCreatedDossierId(null);
  };

  const formatDuration = (sec: number) => {
    const m = Math.floor(sec / 60).toString().padStart(2, '0');
    const s = (sec % 60).toString().padStart(2, '0');
    return `${m}:${s}`;
  };

  return (
    <ProtectedRoute allowedRoles={['SALESPERSON']}>
      <div className="min-h-screen bg-white dark:bg-zinc-950 flex flex-col font-sans text-black dark:text-zinc-50">
        {/* Header */}
        <header className="border-b border-zinc-200 dark:border-zinc-900 bg-white/40 dark:bg-zinc-950/40 backdrop-blur-md px-6 py-4 flex items-center justify-between shadow-sm z-10 shrink-0">
          <div className="flex items-center gap-3">
            <Logo size={32} />
            <div>
              <h1 className="text-sm font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">Onbora</h1>
              <p className="text-[10px] text-zinc-500 dark:text-zinc-400 font-medium">Copilote Commercial de Terrain</p>
            </div>
          </div>
          <div className="flex items-center gap-4">
            <span className="px-2 py-0.5 bg-blue-600/10 border border-blue-600/20 text-blue-600 dark:text-blue-400 rounded-full text-[9px] font-semibold tracking-wide uppercase shrink-0 hidden md:inline-block shadow-sm">
              Intégration simulée pour le MVP
            </span>
            <div className="text-right hidden sm:block">
              <p className="text-xs font-550 text-zinc-900 dark:text-zinc-50">{user?.first_name} {user?.last_name}</p>
              <p className="text-[10px] text-zinc-500 dark:text-zinc-400 font-medium">Commercial</p>
            </div>
             

            <button
              onClick={logout}
              className="px-3 py-1.5 rounded-lg border border-zinc-200 hover:border-zinc-300 bg-transparent text-zinc-700 hover:text-zinc-950 dark:border-zinc-800 dark:hover:border-zinc-700 dark:text-zinc-300 dark:hover:text-zinc-100 text-xs font-550 transition-all cursor-pointer flex items-center gap-1.5"
            >
              <Icons.LogOut size={14} /> Déconnexion
            </button>
          </div>
        </header>

        {/* Dynamic sub-header */}
        {selectedEnterprise && (
          <div className="w-full border-b border-zinc-200 dark:border-zinc-900 bg-zinc-50/50 dark:bg-zinc-950/20 py-2.5 px-6 flex items-center justify-between shrink-0">
            <div className="flex items-center gap-2">
              <div className="px-4 py-2 rounded-xl text-xs font-semibold bg-blue-600 text-white shadow-[0_0_20px_rgba(37,99,235,0.20)]">
                {step === 'brief' && "① Brief de prévisite"}
                {step === 'visit' && "② Rendez-vous client"}
                {step === 'report' && "③ Rapport de visite"}
                {step === 'transmitted' && "④ Dossier Transmis"}
              </div>
            </div>

            {/* Persistent background recording pill */}
            {isRecording && (
              <div className="flex items-center gap-2 bg-red-500/10 border border-red-500/20 px-3 py-1.5 rounded-xl text-[10px] text-red-500 font-semibold animate-pulse">
                <span className="w-1.5 h-1.5 rounded-full bg-red-500 animate-ping" />
                <span>Enregistrement en cours ({formatDuration(recordDuration)})</span>
                <button
                  onClick={handleStopRecording}
                  className="ml-2 bg-red-500 hover:bg-red-600 text-white rounded-lg px-2 py-0.5 text-[9px] cursor-pointer transition-all uppercase"
                >
                  Stop
                </button>
              </div>
            )}
          </div>
        )}

        {/* Dashboard Content */}
        <main className="flex-1 w-full mx-auto p-6 md:p-8 flex flex-col justify-center transition-all duration-300 max-w-3xl">
          
          {/* Step 1: Search & targeting */}
          {step === 'search' && (
            <div className="studio-card p-6 md:p-8 shadow-sm flex flex-col gap-6 animate-fade-in">
              <div className="flex flex-col gap-2">
                <span className="mr-auto px-2 py-0.5 rounded bg-blue-600/10 border border-blue-600/20 text-blue-600 dark:text-blue-400 text-[9px] font-semibold uppercase tracking-wide">
                  Ciblage
                </span>
                <h2 className="text-xl font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">Sélectionner l'entreprise cible</h2>
                <p className="text-xs text-zinc-500 dark:text-zinc-400">Recherchez une entreprise. Les résultats proviennent uniquement des fiches déjà enregistrées.</p>
              </div>

              <div className="relative">
                <input
                  type="text"
                  placeholder="Tapez le nom d'une entreprise ou un secteur"
                  value={searchQuery}
                  onChange={(e) => handleSearchChange(e.target.value)}
                  className="w-full pl-4 pr-10 py-3 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-950/40 text-sm focus:outline-none focus:border-blue-600 transition-all text-zinc-900 dark:text-zinc-50"
                />
                {searching && (
                  <div className="absolute right-3 top-3.5 w-4 h-4 border-2 border-zinc-700 border-t-blue-600 rounded-full animate-spin" />
                )}
                {/* Suggestions */}
                {enterprises.length > 0 && (
                  <div className="mt-4 border border-zinc-200 dark:border-zinc-850 rounded-xl overflow-hidden divide-y divide-zinc-200 dark:divide-zinc-850">
                    {enterprises.map((ent) => (
                      <button
                        key={ent.id}
                        onClick={() => handleSelectEnterprise(ent)}
                        className="w-full p-4 flex items-center justify-between text-left hover:bg-zinc-50 dark:hover:bg-zinc-950/40 transition-all cursor-pointer bg-white dark:bg-zinc-950/10"
                      >
                        <div className="flex flex-col gap-1">
                          <span className="text-xs font-semibold text-zinc-900 dark:text-zinc-200">{ent.name}</span>
                          <div className="flex items-center gap-2 text-[10px] text-zinc-500">
                            <span>{ent.sector}</span>
                            <span>•</span>
                            <span>{ent.location}</span>
                          </div>
                        </div>
                        <span className="text-[10px] font-semibold text-blue-600 dark:text-blue-400">Préparer la visite →</span>
                      </button>
                    ))}
                  </div>
                )}
                <div role="status">
                  {completedQuery && enterprises.length === 0 && (
                    <div className="mt-4 py-6 flex flex-col items-center gap-2 text-center">
                      <Icons.Search size={26} className="text-zinc-400" />
                      <p className="text-[14px] font-semibold text-zinc-900 dark:text-zinc-50 break-words max-w-full">
                        Aucune entreprise trouvée pour « {completedQuery} »
                      </p>
                      <p className="text-[13px] text-zinc-500 dark:text-zinc-400">
                        Vérifiez l&apos;orthographe. Si elle n&apos;est pas encore enregistrée, un administrateur peut l&apos;ajouter.
                      </p>
                    </div>
                  )}
                  {searchFailed && (
                    <div className="mt-4 py-6 flex flex-col items-center gap-2 text-center">
                      <Icons.AlertTriangle size={26} className="text-zinc-400" />
                      <p className="text-[14px] font-semibold text-zinc-900 dark:text-zinc-50">
                        La recherche n&apos;a pas abouti
                      </p>
                      <p className="text-[13px] text-zinc-500 dark:text-zinc-400">
                        Vérifiez votre connexion, puis relancez la recherche.
                      </p>
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}

          {step !== 'search' && (
            <>
                  {/* Step 2: Brief pre-visit */}
                  {step === 'brief' && (
                    <div className="studio-card p-6 md:p-8 shadow-sm flex flex-col gap-6 animate-fade-in">
                      <div className="flex justify-between items-center">
                        <span className="px-2 py-0.5 rounded bg-blue-600/10 border border-blue-600/20 text-blue-600 dark:text-blue-400 text-[9px] font-semibold uppercase tracking-wide">
                          Brief Pré-Visite
                        </span>
                        <button
                          onClick={handleReset}
                          className="text-xs text-zinc-400 hover:text-zinc-650 bg-transparent border-none cursor-pointer font-medium"
                        >
                          Retour
                        </button>
                      </div>

                      {generatingBrief ? (
                        <div className="flex flex-col gap-6 animate-pulse mt-4">
                          <div className="flex flex-col gap-2">
                            <div className="h-5 bg-zinc-200 dark:bg-zinc-800 rounded-md w-1/2" />
                            <div className="flex gap-2">
                              <div className="h-3.5 bg-zinc-200 dark:bg-zinc-800 rounded-md w-20" />
                              <div className="h-3.5 bg-zinc-200 dark:bg-zinc-800 rounded-md w-16" />
                            </div>
                          </div>
                          
                          <div className="flex flex-col gap-3 mt-2">
                            <div className="h-2 bg-zinc-200 dark:bg-zinc-800 rounded-md w-24" />
                            <div className="h-16 bg-zinc-100 dark:bg-zinc-900/50 border border-zinc-200 dark:border-zinc-800 rounded-xl p-4 flex flex-col gap-2">
                              <div className="h-2 bg-zinc-200 dark:bg-zinc-800 rounded-md w-full" />
                              <div className="h-2 bg-zinc-200 dark:bg-zinc-800 rounded-md w-5/6" />
                            </div>
                          </div>

                          <div className="flex flex-col gap-3">
                            <div className="h-2 bg-zinc-200 dark:bg-zinc-800 rounded-md w-32" />
                            <div className="h-20 bg-zinc-100 dark:bg-zinc-900/50 border border-zinc-200 dark:border-zinc-800 rounded-xl p-4 flex flex-col gap-2">
                              <div className="h-2 bg-zinc-200 dark:bg-zinc-800 rounded-md w-11/12" />
                              <div className="h-2 bg-zinc-200 dark:bg-zinc-800 rounded-md w-full" />
                              <div className="h-2 bg-zinc-200 dark:bg-zinc-800 rounded-md w-full" />
                              <div className="h-2 bg-zinc-200 dark:bg-zinc-800 rounded-md w-3/4" />
                            </div>
                          </div>
                          <p className="text-xs text-zinc-500 italic mt-2">Consultation de la fiche et analyse du contexte...</p>
                        </div>
                      ) : visitPrep ? (
                        <div className="flex flex-col gap-6">
                          <div>
                            <h2 className="text-xl font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">
                              {visitPrep.enterprise_details.name}
                            </h2>
                            <div className="flex flex-wrap gap-2 items-center mt-2 text-[10px] text-zinc-500 dark:text-zinc-400">
                              <span className="px-2 py-0.5 rounded bg-zinc-100 dark:bg-zinc-900 text-zinc-800 dark:text-zinc-300 font-550">{visitPrep.enterprise_details.sector}</span>
                              <span>•</span>
                              <span>{visitPrep.enterprise_details.location}</span>
                              <span>•</span>
                              <span>{visitPrep.enterprise_details.approximate_size}</span>
                            </div>
                          </div>

                          {/* Objective */}
                          <div className="p-4 bg-blue-600/5 border border-blue-600/10 rounded-xl flex flex-col gap-1">
                            <span className="text-[10px] font-semibold text-blue-600 dark:text-blue-400 uppercase tracking-wide">Objectif de la visite</span>
                            <p className="text-xs text-zinc-700 dark:text-zinc-300 leading-normal">{visitPrep.meeting_objective}</p>
                          </div>

                          {/* Hypothesis to verify */}
                          <div className="flex flex-col gap-1.5">
                            <span className="text-[10px] font-semibold text-zinc-500 uppercase tracking-wide">Hypothèses à vérifier</span>
                            <p className="text-xs text-zinc-600 dark:text-zinc-400 leading-relaxed bg-zinc-100 dark:bg-zinc-950/20 p-4 border border-zinc-200 dark:border-zinc-800 rounded-xl font-medium">
                              {visitPrep.hypothesis_to_verify}
                            </p>
                          </div>

                          {/* Custom pitch */}
                          <div className="flex flex-col gap-1.5">
                            <span className="text-[10px] font-semibold text-zinc-500 uppercase tracking-wide">Pitch personnalisé suggéré</span>
                            <p className="text-xs text-zinc-600 dark:text-zinc-400 leading-relaxed bg-zinc-100 dark:bg-zinc-950/20 p-4 border border-zinc-200 dark:border-zinc-800 rounded-xl font-medium">
                              {visitPrep.custom_pitch}
                            </p>
                          </div>

                          {/* Key questions */}
                          <div className="flex flex-col gap-1.5">
                            <span className="text-[10px] font-semibold text-zinc-500 uppercase tracking-wide">Questions d'accroche clés</span>
                            <div className="text-xs text-zinc-600 dark:text-zinc-400 leading-relaxed bg-zinc-100 dark:bg-zinc-950/20 p-4 border border-zinc-200 dark:border-zinc-800 rounded-xl whitespace-pre-line font-medium">
                              {visitPrep.key_questions}
                            </div>
                          </div>

                          <button
                            onClick={handleStartVisit}
                            className="w-full py-3 bg-blue-600 hover:bg-blue-700 active:scale-98 text-white rounded-xl text-xs font-semibold transition-all shadow-[0_0_20px_rgba(37,99,235,0.20)] cursor-pointer"
                          >
                            Démarrer le Rendez-vous →
                          </button>
                        </div>
                      ) : null}
                    </div>
                  )}

                  {/* Step 3: Active Visit Mode */}
                  {step === 'visit' && (
                    <div className="w-full flex flex-col gap-5 studio-card p-6 shadow-sm justify-between animate-fade-in">
                      <div className="flex justify-between items-center border-b border-zinc-100 dark:border-zinc-800/60 pb-3">
                        <span className="px-2 py-0.5 rounded bg-red-500/10 border border-red-500/20 text-red-500 text-[9px] font-semibold uppercase tracking-wide animate-pulse">
                          Rendez-vous en cours
                        </span>
                        <span className="text-xs font-semibold text-zinc-900 dark:text-zinc-50 truncate max-w-[200px]">
                          {selectedEnterprise?.name}
                        </span>
                      </div>

                      {/* Dictaphone Audio Recorder */}
                      <div className="studio-subcard rounded-2xl p-6 flex flex-col items-center gap-4 w-full">
                        <span className="text-[10px] font-semibold text-zinc-500 uppercase tracking-wide">Dictaphone Assistant Commercial (Whisper)</span>
                        
                        <div className="flex flex-col items-center gap-4 mt-2">
                          <button
                            onClick={handleToggleRecording}
                            disabled={isProcessingAudio}
                            className={`w-16 h-16 rounded-full flex items-center justify-center transition-all cursor-pointer shadow-md disabled:opacity-50 ${
                              isRecording
                                ? 'bg-red-500 hover:bg-red-650 text-white scale-105 animate-pulse'
                                : 'bg-blue-600 hover:bg-blue-700 text-white shadow-[0_0_20px_rgba(37,99,235,0.20)]'
                            }`}
                          >
                            {isRecording ? (
                              <span className="w-5 h-5 bg-white rounded-sm" />
                            ) : (
                              <span className="w-5 h-5 bg-white rounded-full" />
                            )}
                          </button>
                          
                          {isRecording && (
                            <div className="flex flex-col items-center gap-1 text-center">
                              <span className="text-sm font-extrabold text-red-500">{formatDuration(recordDuration)}</span>
                              <span className="text-[9px] font-550 text-zinc-400">Enregistrement audio en cours...</span>
                            </div>
                          )}

                          {isProcessingAudio && (
                            <div className="flex items-center gap-2 text-[10px] text-blue-600 dark:text-blue-400 font-semibold">
                              <div className="w-3.5 h-3.5 border-2 border-zinc-350 border-t-blue-600 rounded-full animate-spin" />
                              <span>Transcription par Whisper en cours...</span>
                            </div>
                          )}

                          {audioFilePath && !isRecording && !isProcessingAudio && (
                            <div className="text-[10px] text-emerald-600 dark:text-emerald-400 font-semibold flex items-center gap-1.5 bg-emerald-500/5 dark:bg-emerald-500/10 border border-emerald-500/10 px-3 py-1.5 rounded-xl">
                              <Icons.Check size={14} />
                              <span>Audio enregistré et rattaché avec succès ({audioFilePath.split('/').pop()})</span>
                            </div>
                          )}
                        </div>

                        {isRecording && (
                          <div className="flex items-center gap-1 h-10 justify-center w-full mt-3 px-6">
                            {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15].map((i) => {
                              const heights = ['h-3', 'h-6', 'h-9', 'h-5', 'h-10', 'h-7', 'h-11', 'h-6', 'h-9', 'h-4', 'h-8', 'h-3', 'h-7', 'h-5', 'h-3'];
                              const delays = ['0ms', '150ms', '300ms', '450ms', '200ms', '350ms', '100ms', '500ms', '250ms', '400ms', '150ms', '300ms', '450ms', '100ms', '200ms'];
                              return (
                                <span 
                                  key={i} 
                                  className={`w-1 ${heights[i % heights.length]} bg-gradient-to-t from-blue-600 via-blue-400 to-indigo-300 rounded-full`} 
                                  style={{ animationDelay: delays[i % delays.length], animationDuration: '0.8s' }}
                                />
                              );
                            })}
                          </div>
                        )}
                      </div>

                      {/* Raw notes input */}
                      <div className="flex flex-col gap-2">
                        <label className="text-[10px] font-semibold text-zinc-500 uppercase tracking-wide">
                          Notes de réunion & transcription (Éditable)
                        </label>
                        <textarea
                          placeholder="Tapez vos notes ou arrêtez l'enregistrement audio ci-dessus pour transcrire automatiquement la discussion..."
                          value={rawNotes}
                          onChange={(e) => setRawNotes(e.target.value)}
                          rows={5}
                          className="w-full px-4 py-3 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950/40 text-sm focus:outline-none focus:border-blue-600 transition-all text-zinc-900 dark:text-zinc-50 font-medium"
                        />
                      </div>

                      <div className="flex justify-between gap-4 mt-1">
                        <button
                          onClick={() => setStep('brief')}
                          className="px-5 py-2.5 rounded-xl border border-zinc-200 hover:bg-zinc-100 dark:border-zinc-800 dark:hover:bg-zinc-900 text-xs font-semibold text-zinc-700 dark:text-zinc-300 transition-all cursor-pointer"
                        >
                          Retour brief
                        </button>
                        <button
                          onClick={handleGenerateReport}
                          disabled={!rawNotes.trim() || generatingReport}
                          className="flex-1 py-2.5 bg-blue-600 hover:bg-blue-700 text-white rounded-xl text-xs font-semibold transition-all disabled:opacity-50 cursor-pointer shadow-[0_0_20px_rgba(37,99,235,0.20)]"
                        >
                          {generatingReport ? 'Analyse par l\'IA...' : 'Générer le Rapport →'}
                        </button>
                      </div>
                    </div>
                  )}

                  {/* Step 4: Post-Visit Report Analysis & Validation */}
                  {step === 'report' && visitReport && (
                    <div className="w-full flex flex-col gap-5 studio-card p-6 shadow-sm">
                      <div className="flex justify-between items-center border-b border-zinc-100 dark:border-zinc-800/60 pb-3">
                        <span className="px-2 py-0.5 rounded bg-blue-600/10 border border-blue-600/20 text-blue-600 dark:text-blue-400 text-[9px] font-semibold uppercase tracking-wide">
                          Rapport Commercial Généré
                        </span>
                        <span className="text-xs font-semibold text-zinc-900 dark:text-zinc-50 truncate max-w-[160px]">
                          {selectedEnterprise?.name}
                        </span>
                      </div>

                      {/* Executive Summary */}
                      <div className="flex flex-col gap-1">
                        <span className="text-[10px] font-semibold text-zinc-500 uppercase tracking-wide">Résumé analytique de l'IA</span>
                        <p className="text-xs text-zinc-700 dark:text-zinc-300 leading-relaxed studio-subcard p-3.5 rounded-xl font-medium">
                          {visitReport.executive_summary}
                        </p>
                      </div>

                      {/* Needs & Objections */}
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                        <div className="flex flex-col gap-1">
                          <span className="text-[10px] font-semibold text-zinc-500 uppercase tracking-wide">Besoins validés</span>
                          <div className="flex flex-wrap gap-1">
                            {visitReport.confirmed_needs.map((need, idx) => (
                              <span key={idx} className="px-2 py-0.5 rounded bg-blue-600/10 text-blue-600 dark:text-blue-400 border border-blue-600/20 text-[9px] font-semibold">
                                {need}
                              </span>
                            ))}
                          </div>
                        </div>
                        <div className="flex flex-col gap-1">
                          <span className="text-[10px] font-semibold text-zinc-500 uppercase tracking-wide">Objections</span>
                          <div className="flex flex-wrap gap-1">
                            {visitReport.objections_raised.map((obj, idx) => (
                              <span key={idx} className="px-2 py-0.5 rounded bg-red-500/5 text-red-650 dark:text-red-400 border border-red-500/10 text-[9px] font-semibold">
                                {obj}
                              </span>
                            ))}
                          </div>
                        </div>
                      </div>

                      {/* Todo actions */}
                      <div className="flex flex-col gap-1">
                        <span className="text-[10px] font-semibold text-zinc-500 uppercase tracking-wide">Actions recommandées</span>
                        <ul className="text-xs text-zinc-650 dark:text-zinc-400 list-disc pl-4 space-y-0.5">
                          {visitReport.actions_todo.map((act, idx) => (
                            <li key={idx} className="font-medium">{act}</li>
                          ))}
                        </ul>
                      </div>

                      {/* Follow-up email draft */}
                      <div className="flex flex-col gap-1.5">
                        <label className="text-[10px] font-semibold text-zinc-500 uppercase tracking-wide">
                          Email de suivi (Modifiable)
                        </label>
                        <textarea
                          value={emailDraft}
                          onChange={(e) => setEmailDraft(e.target.value)}
                          rows={5}
                          className="w-full px-4 py-3 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-950/40 text-xs font-mono focus:outline-none focus:border-blue-600 transition-all text-zinc-900 dark:text-zinc-50"
                        />
                      </div>

                      <div className="flex justify-between gap-3 mt-1 border-t border-zinc-100 dark:border-zinc-800/60 pt-3">
                        <button
                          onClick={() => window.open(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api/sales/visit-reports/${visitReport.id}/export/`, '_blank')}
                          className="px-3 py-2 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-100 hover:bg-zinc-200 dark:bg-zinc-900 dark:text-zinc-300 dark:hover:bg-zinc-850 text-[10px] font-semibold text-zinc-800 transition-all flex items-center justify-center gap-1 cursor-pointer"
                        >
                          <Icons.Download size={12} /> PDF
                        </button>
                        <button
                          onClick={() => setStep('visit')}
                          className="px-3.5 py-2 rounded-xl border border-zinc-200 dark:border-zinc-800 bg-zinc-100 hover:bg-zinc-200 dark:bg-zinc-900 dark:text-zinc-300 dark:hover:bg-zinc-850 text-[10px] font-semibold text-zinc-800 transition-all cursor-pointer"
                        >
                          Retour notes
                        </button>
                        <button
                          onClick={handleTransmitToKam}
                          disabled={transmitting}
                          className="flex-1 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-xl text-[10px] font-semibold transition-all disabled:opacity-50 cursor-pointer shadow-[0_0_20px_rgba(37,99,235,0.20)] flex items-center justify-center gap-1"
                        >
                          {transmitting ? 'Transmission...' : 'Transmettre'} <Icons.ChevronRight size={12} />
                        </button>
                      </div>
                    </div>
                  )}

                  {/* Step 5: Transmitted screen */}
                  {step === 'transmitted' && (
                    <div className="studio-card p-8 shadow-sm flex flex-col items-center gap-6 text-center animate-fade-in">
                      <div className="w-14 h-14 bg-blue-600/10 border border-blue-600/20 text-blue-600 dark:text-blue-400 rounded-full flex items-center justify-center shadow-[0_0_20px_rgba(37,99,235,0.20)]">
                        <Icons.Check size={24} />
                      </div>
                      <div className="flex flex-col gap-2">
                        <h2 className="text-xl font-semibold text-zinc-900 dark:text-zinc-50">Dossier transmis avec succès</h2>
                        <p className="text-xs text-zinc-400 leading-normal max-w-md mx-auto">
                          Le rapport de visite a été structuré et envoyé à l'espace de suivi sous le dossier **#{createdDossierId}**. Un e-mail de suivi a été préparé pour le prospect.
                        </p>
                      </div>

                      <button
                        onClick={handleReset}
                        className="px-6 py-2.5 bg-blue-600 hover:bg-blue-700 active:scale-98 text-white rounded-xl text-xs font-semibold transition-all cursor-pointer shadow-[0_0_20px_rgba(37,99,235,0.20)]"
                      >
                        Prospecter une autre entreprise
                      </button>
                    </div>
                  )}
            </>
          )}

        </main>
      </div>
    </ProtectedRoute>
  );
}
