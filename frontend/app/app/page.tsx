"use client";

import { AnimatePresence, MotionConfig, motion } from "motion/react";
import { DragEvent, useRef, useState } from "react";
import { Upload } from "lucide-react";
import { SidebarInset, SidebarProvider } from "@/components/ui/sidebar";
import AppHeader from "../components/AppHeader";
import AppSidebar from "../components/AppSidebar";
import Chat, { Selection } from "../components/Chat";
import Composer from "../components/Composer";
import EmptyState from "../components/EmptyState";
import Evidence from "../components/Evidence";
import PdfViewer, { ViewRequest } from "../components/PdfViewer";
import RightPanel from "../components/RightPanel";
import SettingsDialog from "../components/SettingsDialog";
import { ErrorNote } from "../components/shared";
import UploadStatus from "../components/UploadStatus";
import { fade } from "../lib/motion";
import { ProviderId } from "../lib/providers";
import { useChat } from "../lib/useChat";
import { useDocuments } from "../lib/useDocuments";
import { useIsWide } from "../lib/useIsWide";

export default function Home() {
  // The API key lives only in this state: reloading or closing the page forgets it.
  const [provider, setProvider] = useState<ProviderId>("gemini");
  const [apiKey, setApiKey] = useState("");
  const [model, setModel] = useState("");
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [question, setQuestion] = useState("");
  const [selection, setSelection] = useState<Selection | null>(null);
  const [dragging, setDragging] = useState(false);
  const library = useDocuments();
  const chat = useChat(library.version);
  const picker = useRef<HTMLInputElement>(null);
  const composer = useRef<HTMLTextAreaElement>(null);

  // The evidence panel stays closed until there is something to show.
  const wide = useIsWide();
  const [besideOpen, setBesideOpen] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const setEvidenceOpen = wide ? setBesideOpen : setDrawerOpen;

  // The chosen citation, or else the latest answer's first one.
  const chosen = chat.turns.find((turn) => turn.id === selection?.turnId);
  const shown = chosen ?? chat.turns.findLast((turn) => turn.response);
  const evidence = shown?.response;
  const evidenceOpen = Boolean(evidence) && (wide ? besideOpen : drawerOpen);

  // The right-hand area shows the PDF viewer if a file is open, and the evidence otherwise.
  const [view, setView] = useState<ViewRequest | null>(null);
  // Deleting a document closes its viewer.
  const viewed = library.documents?.find((document) => document.document_id === view?.documentId);
  const panelOpen = Boolean(viewed) || evidenceOpen;

  function openPdf(documentId: string, page = 1) {
    setView({ documentId, page, request: Date.now() });
  }

  function closePanel() {
    setView(null);
    setEvidenceOpen(false);
  }

  /** Clear the key and model, so a key is never sent to another company. */
  function changeProvider(next: ProviderId) {
    setProvider(next);
    setApiKey("");
    setModel("");
  }

  async function ask() {
    const asked = question.trim();
    if (!asked || chat.busy) return;
    if (!apiKey.trim()) {
      setSettingsOpen(true); // the question stays in the box
      return;
    }
    setQuestion("");
    setSelection(null);
    const response = await chat.ask(asked, provider, model, apiKey);
    // Give the question back if it failed, unless a new one has been typed.
    if (!response) setQuestion((current) => current || asked);
    // Show the evidence beside the chat. A drawer would cover the answer, so it waits.
    else if (response.sources.length > 0) setBesideOpen(true);
  }

  function select(next: Selection) {
    setView(null);
    setSelection(next);
    setEvidenceOpen(true);
  }

  function newConversation() {
    chat.clear();
    setView(null);
    setSelection(null);
    setQuestion("");
    setBesideOpen(false);
    setDrawerOpen(false);
  }

  function pickExample(example: string) {
    setQuestion(example);
    composer.current?.focus();
  }

  function onDragOver(event: DragEvent) {
    if (!event.dataTransfer.types.includes("Files")) return;
    event.preventDefault(); // allows dropping, and stops the browser opening the file
    setDragging(true);
  }

  function onDrop(event: DragEvent) {
    event.preventDefault();
    setDragging(false);
    library.upload(Array.from(event.dataTransfer.files));
  }

  const openPicker = () => picker.current?.click();

  return (
    <MotionConfig reducedMotion="user">
      <SidebarProvider
        style={{ "--sidebar-width": "15rem" } as React.CSSProperties}
        className="h-svh overflow-hidden"
        onDragOver={onDragOver}
        onDragLeave={(event) => {
          // Moving between elements inside the page also fires this.
          if (!event.currentTarget.contains(event.relatedTarget as Node)) setDragging(false);
        }}
        onDrop={onDrop}
      >
        <input
          ref={picker}
          type="file"
          accept="application/pdf,.pdf"
          multiple
          hidden
          onChange={(event) => {
            library.upload(Array.from(event.target.files ?? []));
            event.target.value = ""; // so the same file can be picked again
          }}
        />

        <AppSidebar
          library={library}
          onNewConversation={newConversation}
          canStartNew={chat.turns.length > 0 && !chat.busy}
          onUpload={openPicker}
          onSettings={() => setSettingsOpen(true)}
          onOpenDocument={openPdf}
          openDocumentId={viewed?.document_id}
        />

        <SidebarInset className="chat-backdrop min-h-0 min-w-0">
          <AppHeader
            hasKey={apiKey.trim() !== ""}
            provider={provider}
            model={model}
            onSettings={() => setSettingsOpen(true)}
            hasPanel={Boolean(viewed || evidence)}
            panelOpen={panelOpen}
            onTogglePanel={() => (panelOpen ? closePanel() : setEvidenceOpen(true))}
          />

          <div className="min-h-0 flex-1 overflow-y-auto [scrollbar-gutter:stable]">
            <div className="mx-auto max-w-3xl space-y-4 px-4 py-6">
              {library.error && <ErrorNote message={library.error} onRetry={library.retry} />}
              {chat.turns.length > 0 ? (
                <Chat turns={chat.turns} selection={selection} onSelect={select} onView={openPdf} />
              ) : (
                library.documents && (
                  <EmptyState
                    documents={library.documents}
                    busy={library.busy !== ""}
                    onUpload={openPicker}
                    onExample={pickExample}
                  />
                )
              )}
            </div>
          </div>

          {/* Reserves the same scrollbar space as the chat above, so the two columns line up. */}
          <div className="overflow-hidden [scrollbar-gutter:stable]">
           <div className="mx-auto max-w-3xl space-y-2 px-4 pb-4">
            <UploadStatus library={library} />
            <Composer
              ref={composer}
              value={question}
              onChange={setQuestion}
              onSubmit={ask}
              onUpload={openPicker}
              canSend={!chat.busy}
              uploading={library.busy !== ""}
            />
           </div>
          </div>
        </SidebarInset>

        <RightPanel
          wide={wide}
          open={panelOpen}
          onClose={closePanel}
          title={viewed ? "PDF preview" : "Evidence"}
          onBack={viewed && evidence ? () => { setView(null); setEvidenceOpen(true); } : undefined}
          large={Boolean(viewed)}
        >
          {view && viewed ? (
            <PdfViewer key={viewed.document_id} view={view} fileName={viewed.file_name} />
          ) : (
            shown?.response && (
              <Evidence
                question={shown.question}
                response={shown.response}
                selected={chosen ? selection!.index : 0}
                onSelect={(index) => setSelection({ turnId: shown.id, index })}
                onView={openPdf}
              />
            )
          )}
        </RightPanel>

        <SettingsDialog
          open={settingsOpen}
          onClose={() => setSettingsOpen(false)}
          provider={provider}
          onProvider={changeProvider}
          apiKey={apiKey}
          onApiKey={setApiKey}
          model={model}
          onModel={setModel}
        />

        <AnimatePresence>
          {dragging && (
            <motion.div
              variants={fade}
              initial="hidden"
              animate="shown"
              exit="gone"
              className="pointer-events-none fixed inset-0 z-50 grid place-items-center bg-teal-soft/90 p-4"
            >
              <p className="flex items-center gap-3 rounded-md border-2 border-dashed border-teal bg-white px-6 py-5 font-medium">
                <Upload aria-hidden className="size-5 text-teal" />
                {library.busy ? "Please wait for the current upload" : "Drop PDFs to upload"}
              </p>
            </motion.div>
          )}
        </AnimatePresence>
      </SidebarProvider>
    </MotionConfig>
  );
}
