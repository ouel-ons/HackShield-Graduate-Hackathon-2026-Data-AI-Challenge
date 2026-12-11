
"use client";

import { create } from "zustand";
import { toast } from "sonner";

import { api } from "@/lib/api";
import type {
  Claim,
  ProcessingResult,
} from "@/types/api";

interface Workspace {
  claims: Claim[];
  results: Record<string, ProcessingResult>;
  connected: boolean;
  loading: boolean;
  analyzing: boolean;
  error: string | null;
  lastAnalysis: string | null;

  initialize: () => Promise<void>;
  checkHealth: () => Promise<void>;
  analyzeAll: () => Promise<void>;
  analyzeClaim: (id: string) => Promise<void>;
}

export const useWorkspace = create<Workspace>((set, get) => ({
  claims: [],
  results: {},
  connected: false,
  loading: false,
  analyzing: false,
  error: null,
  lastAnalysis: null,

  checkHealth: async () => {
    try {
      const health = await api.health();
      set({ connected: health.pipeline_ready });
    } catch {
      set({ connected: false });
    }
  },

  initialize: async () => {
    if (get().loading) return;

    set({ loading: true, error: null });

    try {
      const [health, claims] = await Promise.all([
        api.health(),
        api.claims(),
      ]);

      set({
        connected: health.pipeline_ready,
        claims,
      });
    } catch (error) {
      set({
        connected: false,
        error: String(error),
      });
    } finally {
      set({ loading: false });
    }
  },

  analyzeAll: async () => {
    if (get().analyzing) return;

    set({ analyzing: true, error: null });

    try {
      const response = await api.analyzeBatch();

      set({
        results: Object.fromEntries(
          response.results.map((result) => [
            result.claim_id,
            result,
          ]),
        ),
        lastAnalysis: new Date().toISOString(),
      });

      if (response.failed > 0) {
        toast.warning(`${response.failed} claims failed`);
      } else {
        toast.success("Portfolio analysis completed");
      }
    } catch (error) {
      set({ error: String(error) });
      toast.error("Portfolio analysis failed");
    } finally {
      set({ analyzing: false });
    }
  },

  analyzeClaim: async (id) => {
    if (get().analyzing) return;

    set({ analyzing: true, error: null });

    try {
      const result = await api.analyze(id);

      set((state) => ({
        results: {
          ...state.results,
          [id]: result,
        },
        lastAnalysis: new Date().toISOString(),
      }));

      if (!result.decision) {
        toast.warning("No valid decision produced");
      } else {
        toast.success(`Claim ${id} analyzed`);
      }
    } catch (error) {
      set({ error: String(error) });
      toast.error("Claim analysis failed");
    } finally {
      set({ analyzing: false });
    }
  },
}));
