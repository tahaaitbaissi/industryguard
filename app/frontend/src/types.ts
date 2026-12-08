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
  triggeredAt: string;
  acknowledgedAt: string | null;
  closedAt: string | null;
  lastPredictionId: string | null;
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
  createdAt: string;
  startedAt: string | null;
  completedAt: string | null;
}

export interface InferenceHealth {
  status: string;
}
