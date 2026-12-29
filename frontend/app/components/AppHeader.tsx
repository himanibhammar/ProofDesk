"use client";

import { KeyRound, PanelRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { SidebarTrigger } from "@/components/ui/sidebar";
import { PROVIDERS, ProviderId } from "../lib/providers";

type Props = {
  hasKey: boolean;
  provider: ProviderId;
  model: string;
  onSettings: () => void;
  hasPanel: boolean; // there is evidence or a PDF to show
  panelOpen: boolean;
  onTogglePanel: () => void;
};

export default function AppHeader(props: Props) {
  const { label, defaultModel } = PROVIDERS[props.provider];
  return (
    <header className="flex h-12 shrink-0 items-center gap-2 border-b bg-white px-3">
      <SidebarTrigger />
      <p className="ml-auto min-w-0 truncate text-xs text-muted-foreground">
        {label} · {props.model.trim() || defaultModel}
      </p>
      <Button variant={props.hasKey ? "outline" : "default"} size="sm" onClick={props.onSettings}>
        <KeyRound aria-hidden /> {props.hasKey ? "Key set" : "Add key"}
      </Button>
      {props.hasPanel && (
        <Button
          variant="ghost"
          size="icon-sm"
          aria-label="Side panel"
          aria-expanded={props.panelOpen}
          onClick={props.onTogglePanel}
        >
          <PanelRight aria-hidden />
        </Button>
      )}
    </header>
  );
}
