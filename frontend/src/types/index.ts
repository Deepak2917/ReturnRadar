export type LanguageCode = "en" | "te" | "hi";
export type PreferenceLanguage = "auto" | LanguageCode;

export interface WindowAssessment {
  window_type: "return" | "replacement" | "warranty";
  status:
    | "window_open"
    | "closing_today"
    | "expired"
    | "unavailable"
    | "missing_information";
  start_date: string | null;
  deadline_date: string | null;
  days_remaining: number | null;
  duration_value: number | null;
  duration_unit: string | null;
  counting_basis: string | null;
  missing_fields: string[];
  notes?: string | null;
  localized_window_name?: string;
  localized_status?: string;
  localized_explanation?: string;
}

export interface PurchaseItem {
  id: number;
  product_id: number | null;
  product_name: string;
  brand: string;
  category: string;
  model_number: string | null;
  seller_id: number | null;
  seller_name: string;
  purchase_amount: number;
  currency: string;
  purchase_date: string | null;
  delivery_date: string | null;
  invoice_reference: string | null;
  order_reference: string | null;
  return_duration_days: number | null;
  return_counting_basis: string;
  replacement_duration_days: number | null;
  replacement_counting_basis: string;
  warranty_duration_months: number | null;
  warranty_start_date: string | null;
  warranty_provider: string | null;
  notes: string | null;
  is_demo: boolean;
  reference_date_used: string;
  windows: {
    return: WindowAssessment;
    replacement: WindowAssessment;
    warranty: WindowAssessment;
  };
  created_at: string;
}

export interface ClauseEvidence {
  clause_id: number;
  clause_code: string;
  section_title: string;
  clause_type: string;
  category: string;
  seller_name: string;
  remedy_type: string;
  source_page: number;
  document_id?: number;
  document_title: string;
  policy_version: string;
  source_name?: string;
  language?: LanguageCode;
  content: string;
  localized_summary?: string;
  duration_value?: number | null;
  duration_unit?: string | null;
  counting_basis?: string | null;
  is_mandatory_exception?: boolean;
  similarity_score?: number;
  retrieval_channel?: string;
  retrieval_method?: string;
}

export interface ClarificationPrompt {
  key: string;
  question_en: string;
  question_te: string;
  question_hi: string;
  question?: string;
  yes_label?: string;
  no_label?: string;
  options: string[];
}

export interface EligibilityAssessment {
  overall_status: string;
  recommended_route: string;
  summary_key: string;
  response_language?: LanguageCode;
  localized_overall_status?: string;
  localized_issue_label?: string;
  localized_route_label?: string;
  answer_summary?: string;
  recommendation_text?: string;
  windows: {
    return: WindowAssessment;
    replacement: WindowAssessment;
    warranty: WindowAssessment;
  };
  triggered_exclusions: Array<{
    clause_id: number;
    clause_code: string;
    section_title: string;
    seller_name: string;
    source_page: number;
    content: string;
    reason: string;
    localized_explanation?: string;
  }>;
  required_conditions_met: string[];
  missing_conditions: ClarificationPrompt[];
  alternative_options: Array<{
    route: string;
    status: string;
    title: string;
    localized_title?: string;
    deadline_date?: string | null;
    days_remaining?: number | null;
    clause_code?: string;
    source_page?: number;
    details: string;
    localized_details?: string;
  }>;
  conflicts_detected: PolicyConflict[];
  precautionary_deadline: string | null;
  disclaimer: string;
}

export interface PolicyConflict {
  conflict_id: string;
  seller_name: string;
  category: string;
  remedy_type: string;
  semantic_similarity: number | null;
  review_required: boolean;
  precautionary_shorter_window_days: number | null;
  detected_difference: string;
  localized_explanation?: string;
  source_a: Record<string, any>;
  source_b: Record<string, any>;
  note: string;
}

export interface SearchResponse {
  status: "ok" | "no_match" | "live_api_unavailable" | "param2_error";
  mode: string;
  error_code?: string | null;
  message?: string | null;
  sanitized_query: string;
  detected_language?: LanguageCode;
  response_language?: LanguageCode;
  language_source?: "auto_detected" | "manual_override";
  is_mixed?: boolean;
  ambiguous_products: boolean;
  ambiguous_message?: string | null;
  candidate_purchases: Array<{
    score: number;
    match_method: string;
    purchase: PurchaseItem;
  }>;
  selected_purchase: PurchaseItem | null;
  issue_match: {
    issue_category: string;
    score: number;
    matched_example?: string | null;
    method: string;
  } | null;
  channels: {
    general: ClauseEvidence[];
    conditions: ClauseEvidence[];
    exceptions: ClauseEvidence[];
    alternatives: ClauseEvidence[];
  };
  assessment: EligibilityAssessment | null;
}

export interface UserPreferences {
  preferred_language: PreferenceLanguage;
  timezone: string;
  currency: string;
  show_demo_data: boolean;
  use_demo_reference_date: boolean;
}
