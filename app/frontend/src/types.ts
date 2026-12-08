/** Shapes returned by the IndustryGuard gateway. */

export interface LoginResponse {
  accessToken: string;
  tokenType: string;
  expiresIn: number;
  userId: string;
  tenantId: string;
  role: string;
  fullName: string;
}

export interface UserProfile {
  id: string;
  tenantId: string;
  email: string;
  fullName: string;
  role: string;
  active: boolean;
}

export interface Site {
  id: string;
  name: string;
  country: string | null;
  active: boolean;
}

export interface CreateSiteInput {
  name: string;
  country: string;
}

export interface Asset {
  id: string;
  siteId: string;
  code: string;
  name: string;
  category: string | null;
  criticality: string | null;
  active: boolean;
}

export interface Alert {
  id: string;
  ruleId: string;
  assetId: string;
  status: string;
  severity: string;
  message: string;
  faultClass: string | null;
  confidence: number | null;
  confirmations: number;
  triggeredAt: string;
  slaDueAt: string | null;
  acknowledgedAt: string | null;
  closedAt: string | null;
  lastPredictionId: string | null;
}

export interface SparePart {
  sku: string;
  quantity: number;
}

export interface CompleteWorkOrderInput {
  verdict: 'CONFIRMED' | 'FALSE_POSITIVE';
  rootCause: string;
  confirmedLabel: string;
  notes?: string;
  spareParts: SparePart[];
}

export interface WorkOrder {
  id: string;
  alertId: string;
  assetId: string;
  title: string;
  description: string | null;
  assignee: string | null;
  status: string;
  priority: string;
  verdict: string | null;
  rootCause: string | null;
  confirmedLabel: string | null;
  notes: string | null;
  spareParts: SparePart[];
  createdAt: string;
  startedAt: string | null;
  completedAt: string | null;
}

export interface InferenceHealth {
  status: string;
}

export interface ModelVersion {
  id: string;
  name: string;
  version: string;
  stage: string;
  artifactChecksum: string;
  metrics: Record<string, number>;
  createdAt: string;
  promotedAt: string | null;
}

export interface CreateModelInput {
  name: string;
  version: string;
  artifactChecksum: string;
  metrics: Record<string, number>;
}

export interface ReportSummary {
  openAlerts: number;
  acknowledgedAlerts: number;
  closedAlerts: number;
  slaBreachedAlerts: number;
  measurements: number;
  assets: number;
  workOrders: number;
  completedWorkOrders: number;
  acknowledgementRate: number | null;
  meanTimeToRepairHours: number | null;
  generatedAt: string;
}
