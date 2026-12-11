
export type Route =
  | "automatic"
  | "human_review"
  | "fraud_review";

export type Risk = "low" | "medium" | "high" | "unknown";

export interface Claim {
  claim_id: string;
  policy_id: string;
  incident?: {
    date: string;
    type: string;
    description: string;
    location?: string;
  };
  estimated_amount_eur?: number;
  attachments?: {
    type: string;
    path: string;
  }[];
}

export interface Evidence {
  evidence_id: string;
  source_type: string;
  source_ref?: string;
  claim: string;
  confidence: number;
  attributes: Record<string, unknown>;
}

export interface Citation {
  evidence_id: string;
  clause_id?: string | null;
  explanation: string;
}

export interface FraudSignal {
  code: string;
  description: string;
  weight: number;
  evidence_ids: string[];
}

export interface EvidenceStore {
  claim_id: string;
  domain: string;
  evidences: Evidence[];
  fraud: {
    score: number;
    signals: string[];
  };
  consistency: {
    status: string;
    issues: string[];
  };
}

export interface Decision {
  claim_id: string;
  coverage_decision: "covered" | "not_covered" | "undetermined";
  route: Route;
  fraud_score: number;
  fraud_risk: Risk;
  fraud_signals: string[];
  eligible_amount_eur: number | null;
  citations: Citation[];
  confidence: number;
  needs_human_review: boolean;
  explanation: string;
}

export interface ProcessingIssue {
  stage: string;
  code: string;
  message: string;
  source?: string | null;
}

export interface ProcessingResult {
  claim_id: string;
  status: string;
  evidence_store: EvidenceStore | null;
  decision: Decision | null;
  fraud_trace?: FraudSignal[];
  issues: ProcessingIssue[];
  timings_ms: Record<string, number>;
  total_time_ms: number;
}

export interface BatchResponse {
  total: number;
  completed: number;
  needs_human_review: number;
  failed: number;
  results: ProcessingResult[];
}

export interface Health {
  pipeline_ready: boolean;
  status?: string;
}
