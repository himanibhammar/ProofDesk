"use client";

import { KeyboardEvent } from "react";
import { Info } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { PROVIDERS, ProviderId } from "../lib/providers";

type Props = {
  open: boolean;
  onClose: () => void;
  provider: ProviderId;
  onProvider: (value: ProviderId) => void;
  apiKey: string;
  onApiKey: (value: string) => void;
  model: string;
  onModel: (value: string) => void;
};

export default function SettingsDialog(props: Props) {
  const { open, onClose, provider, onProvider, apiKey, onApiKey, model, onModel } = props;
  const { label, company, defaultModel, dataUse } = PROVIDERS[provider];
  const closeOnEnter = (event: KeyboardEvent) => event.key === "Enter" && onClose();

  return (
    <Dialog open={open} onOpenChange={(next) => !next && onClose()}>
      <DialogContent className="gap-4 p-5 sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Settings</DialogTitle>
          <DialogDescription>Answers come from the provider you choose, using your own key.</DialogDescription>
        </DialogHeader>

        {/* Deliberately not in a <form>, so the browser does not offer to save the key. */}
        <div className="space-y-1.5">
          <Label htmlFor="provider">Provider</Label>
          <select
            id="provider"
            value={provider}
            onChange={(event) => onProvider(event.target.value as ProviderId)}
            className="h-8 w-full rounded-lg border border-input bg-transparent px-2 text-sm outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50"
          >
            {Object.entries(PROVIDERS).map(([id, option]) => (
              <option key={id} value={id}>
                {option.label}
              </option>
            ))}
          </select>
          <p className="text-xs text-muted-foreground">Changing it clears the key and model.</p>
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="api-key">{label} API key</Label>
          <Input
            id="api-key"
            type="password"
            value={apiKey}
            onChange={(event) => onApiKey(event.target.value)}
            onKeyDown={closeOnEnter}
            autoComplete="new-password"
            spellCheck={false}
          />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="model">Model name (optional)</Label>
          <Input
            id="model"
            value={model}
            onChange={(event) => onModel(event.target.value)}
            onKeyDown={closeOnEnter}
            placeholder={`Default: ${defaultModel}`}
            spellCheck={false}
          />
        </div>

        <p className="flex gap-2 rounded-md bg-muted p-3 text-xs leading-5 text-muted-foreground">
          <Info aria-hidden className="mt-0.5 size-4 shrink-0" />
          <span>
            Your key stays in this page and is forgotten on reload. Questions, with excerpts and
            opening lines from your documents, are sent to {company}. {dataUse}
          </span>
        </p>

        <Button className="justify-self-end" onClick={onClose}>
          Done
        </Button>
      </DialogContent>
    </Dialog>
  );
}
