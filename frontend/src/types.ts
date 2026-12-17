export type Issue = {
  id: number;
  github_issue_id?: number | null;
  repository?: string | null;
  issue_number?: number | null;
  title: string;
  body?: string | null;
  state?: string | null;
  html_url?: string | null;
  labels?: string[] | string | null;
  predicted_category?: string | null;
  predicted_priority?: string | null;
  classification_confidence?: number | null;
  prediction_model_version?: string | null;
  prediction_explanation?: string | null;
  duplicate_of_issue_id?: number | null;
  duplicate_similarity?: number | null;
  created_at?: string | null;
  updated_at?: string | null;
  github_created_at?: string | null;
  github_updated_at?: string | null;
};

export type IssuePage = { items: Issue[]; total: number };

export type SyncResult = {
  status: string;
  repository: string;
  state: string;
  fetched: number;
  issues_processed: number;
  pull_requests_filtered: number;
  created: number;
  updated: number;
  predicted: number;
  total_processed: number;
};
