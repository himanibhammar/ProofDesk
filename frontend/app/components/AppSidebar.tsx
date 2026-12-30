"use client";

import { AnimatePresence, motion } from "motion/react";
import { useState } from "react";
import { FileText, Layers, LogOut, MessageSquarePlus, Settings, Trash2, Upload } from "lucide-react";
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarInput,
  SidebarMenu,
  SidebarMenuAction,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarRail,
  useSidebar,
} from "@/components/ui/sidebar";
import { Skeleton } from "@/components/ui/skeleton";
import { rise } from "../lib/motion";
import { signOut } from "../lib/api";
import { useUsername } from "../lib/auth";
import { Library } from "../lib/useDocuments";

type Props = {
  library: Library;
  onNewConversation: () => void;
  canStartNew: boolean;
  onUpload: () => void;
  onSettings: () => void;
  onOpenDocument: (documentId: string) => void;
  openDocumentId?: string;
};

/** Built on the structure of shadcn/ui's sidebar block: header, content, footer and rail. */
export default function AppSidebar(props: Props) {
  const { library, onNewConversation, canStartNew, onUpload, onSettings } = props;
  const [filter, setFilter] = useState("");
  const username = useUsername();
  const { setOpenMobile } = useSidebar();
  const { documents, busy, error } = library;
  const matches = documents?.filter((document) =>
    document.file_name.toLowerCase().includes(filter.trim().toLowerCase()),
  );

  /** On narrow screens the sidebar is a drawer: close it so the result can be seen. */
  const closeThen = (action: () => void) => () => {
    setOpenMobile(false);
    action();
  };

  return (
    <Sidebar collapsible="icon">
      <SidebarHeader>
        <div className="flex items-center gap-2.5 py-1">
          <span className="grid size-8 shrink-0 place-items-center rounded-md bg-teal text-white">
            <Layers aria-hidden className="size-4" />
          </span>
          <div className="min-w-0 group-data-[collapsible=icon]:hidden">
            <h1 className="text-base leading-5 font-semibold">ProofDesk</h1>
            <p className="text-xs text-sidebar-foreground/70">No proof, no answer.</p>
          </div>
        </div>
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton
              tooltip="New conversation"
              disabled={!canStartNew}
              onClick={closeThen(onNewConversation)}
              className="border border-sidebar-border"
            >
              <MessageSquarePlus />
              <span>New conversation</span>
            </SidebarMenuButton>
          </SidebarMenuItem>
          <SidebarMenuItem>
            <SidebarMenuButton tooltip="Upload PDFs" disabled={busy !== ""} onClick={closeThen(onUpload)}>
              <Upload />
              <span>Upload PDFs</span>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarHeader>

      <SidebarContent className="group-data-[collapsible=icon]:hidden">
        <SidebarGroup>
          <SidebarGroupLabel className="text-sidebar-foreground/60">
            Documents{documents ? ` (${documents.length})` : ""}
          </SidebarGroupLabel>
          <SidebarGroupContent>
            {documents && documents.length > 0 && (
              <SidebarInput
                value={filter}
                onChange={(event) => setFilter(event.target.value)}
                placeholder="Filter by file name"
                aria-label="Filter documents"
                className="mb-2 border-sidebar-border bg-transparent placeholder:text-sidebar-foreground/50"
              />
            )}
            <SidebarMenu>
              {documents === null && !error && (
                // Fixed widths: shadcn's SidebarMenuSkeleton picks a random width, which differs
                // between the server and the browser and breaks hydration.
                <li aria-hidden className="space-y-3 px-2 py-1">
                  <Skeleton className="h-4 w-4/5 bg-sidebar-accent" />
                  <Skeleton className="h-4 w-3/5 bg-sidebar-accent" />
                </li>
              )}
              <AnimatePresence initial={false}>
                {matches?.map((document) => (
                  <motion.li
                    key={document.document_id}
                    variants={rise}
                    initial="hidden"
                    animate="shown"
                    exit="gone"
                    data-sidebar="menu-item"
                    className="group/menu-item relative"
                  >
                    <button
                      type="button"
                      onClick={closeThen(() => props.onOpenDocument(document.document_id))}
                      aria-current={props.openDocumentId === document.document_id}
                      className="flex w-full cursor-pointer items-start gap-2 rounded-md py-1.5 pr-8 pl-2 text-left hover:bg-sidebar-accent focus-visible:outline-2 focus-visible:outline-sidebar-ring aria-[current=true]:bg-sidebar-accent"
                    >
                      <FileText aria-hidden className="mt-0.5 size-4 shrink-0 text-sidebar-ring" />
                      <span className="min-w-0 text-sm">
                        <span className="block truncate" title={document.file_name}>
                          {document.file_name}
                        </span>
                        <span className="block text-xs text-sidebar-foreground/60">
                          {document.page_count} {document.page_count === 1 ? "page" : "pages"}
                        </span>
                      </span>
                    </button>
                    <SidebarMenuAction
                      aria-label={`Delete ${document.file_name}`}
                      disabled={busy !== ""}
                      onClick={() => library.remove(document.document_id)}
                      className="top-2.5 text-sidebar-foreground/60 hover:text-white disabled:opacity-40"
                    >
                      <Trash2 />
                    </SidebarMenuAction>
                  </motion.li>
                ))}
              </AnimatePresence>
            </SidebarMenu>
            {documents?.length === 0 && (
              <p className="px-2 text-sm text-sidebar-foreground/60">No documents yet.</p>
            )}
            {documents && documents.length > 0 && matches?.length === 0 && (
              <p className="px-2 text-sm text-sidebar-foreground/60">No file name matches.</p>
            )}
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>

      <SidebarFooter className="mt-auto border-t border-sidebar-border">
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton tooltip="Settings" onClick={closeThen(onSettings)}>
              <Settings />
              <span>Settings</span>
            </SidebarMenuButton>
          </SidebarMenuItem>
          <SidebarMenuItem>
            <SidebarMenuButton tooltip="Sign out" onClick={() => signOut()}>
              <LogOut />
              <span className="min-w-0 truncate">
                Sign out <span className="text-sidebar-foreground/60">({username})</span>
              </span>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarFooter>
      <SidebarRail />
    </Sidebar>
  );
}
