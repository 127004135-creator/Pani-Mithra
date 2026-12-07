import type {
  AvailabilityRecord,
  Booking,
  DiscoveryItem,
  NotificationItem,
  Skill,
  UrgentRequest,
  User,
} from "./types";

const API_BASE = "/api";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options?.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      if (err?.detail) detail = typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail);
    } catch {
      // keep default
    }
    throw new Error(detail);
  }
  return res.json();
}

export function cacheSave(key: string, data: unknown): void {
  try {
    localStorage.setItem(`panimitra:${key}`, JSON.stringify(data));
  } catch {
    // ignore quota errors
  }
}

export function cacheLoad<T>(key: string): T | null {
  try {
    const raw = localStorage.getItem(`panimitra:${key}`);
    return raw ? (JSON.parse(raw) as T) : null;
  } catch {
    return null;
  }
}

export const api = {
  // Auth
  requestOtp: (phone: string) =>
    request<{
      status: string;
      phone: string;
      existing_user: boolean;
      existing_role: string | null;
      existing_name: string | null;
      demo_otp: string;
      sms_preview: string;
    }>("/auth/request-otp", { method: "POST", body: JSON.stringify({ phone }) }),

  verifyOtp: (payload: {
    phone: string;
    code: string;
    name?: string;
    role?: string;
    language?: string;
    village?: string;
    mandal?: string;
    district?: string;
  }) => request<User>("/auth/verify-otp", { method: "POST", body: JSON.stringify(payload) }),

  listDemoUsers: () => request<User[]>("/auth/demo-users"),
  getMe: (userId: number) => request<User>(`/auth/me/${userId}`),
  updateMe: (userId: number, payload: Partial<User>) =>
    request<User>(`/auth/me/${userId}`, { method: "PATCH", body: JSON.stringify(payload) }),

  // Skills & Discovery
  getSkills: () => request<Skill[]>("/skills"),
  discover: (params: Record<string, string | number | undefined>) => {
    const qs = new URLSearchParams();
    for (const [k, v] of Object.entries(params)) {
      if (v !== undefined && v !== "" && v !== null) qs.set(k, String(v));
    }
    return request<DiscoveryItem[]>(`/discovery?${qs.toString()}`);
  },

  // Profiles
  getTeam: (teamId: number) => request<any>(`/teams/${teamId}`),
  updateTeam: (teamId: number, payload: any) =>
    request<any>(`/teams/${teamId}`, { method: "PUT", body: JSON.stringify(payload) }),
  addTeamMember: (teamId: number, payload: { member_name: string; member_phone: string; primary_skill: string }) =>
    request<any>(`/teams/${teamId}/members`, { method: "POST", body: JSON.stringify(payload) }),
  removeTeamMember: (teamId: number, memberId: number) =>
    request<any>(`/teams/${teamId}/members/${memberId}`, { method: "DELETE" }),

  getWorker: (workerId: number) => request<any>(`/workers/${workerId}`),
  updateWorker: (workerId: number, payload: any) =>
    request<any>(`/workers/${workerId}`, { method: "PATCH", body: JSON.stringify(payload) }),

  // Availability
  getAvailability: (ownerType: "team" | "worker", ownerId: number) =>
    request<AvailabilityRecord[]>(`/availability/${ownerType}/${ownerId}`),
  upsertAvailability: (payload: {
    owner_type: "team" | "worker";
    owner_id: number;
    date: string;
    status: string;
    available_slots: number;
    total_slots?: number;
    notes?: string;
  }) => request<AvailabilityRecord>("/availability", { method: "PUT", body: JSON.stringify(payload) }),

  // Bookings & Payments & Reviews
  getBookings: (params: Record<string, string | number | undefined>) => {
    const qs = new URLSearchParams();
    for (const [k, v] of Object.entries(params)) {
      if (v !== undefined && v !== "") qs.set(k, String(v));
    }
    return request<Booking[]>(`/bookings?${qs.toString()}`);
  },
  createBooking: (payload: any) =>
    request<Booking>("/bookings", { method: "POST", body: JSON.stringify(payload) }),
  acceptBooking: (bookingId: number, actorUserId: number) =>
    request<Booking>(`/bookings/${bookingId}/accept`, {
      method: "POST",
      body: JSON.stringify({ actor_user_id: actorUserId, consent_exact_location: true }),
    }),
  rejectBooking: (bookingId: number, actorUserId: number, reason = "") =>
    request<Booking>(`/bookings/${bookingId}/reject`, {
      method: "POST",
      body: JSON.stringify({ actor_user_id: actorUserId, reason }),
    }),
  cancelBooking: (bookingId: number, actorUserId: number, reason = "") =>
    request<Booking>(`/bookings/${bookingId}/cancel`, {
      method: "POST",
      body: JSON.stringify({ actor_user_id: actorUserId, reason }),
    }),
  completeBooking: (bookingId: number, actorUserId: number) =>
    request<Booking>(`/bookings/${bookingId}/complete`, {
      method: "POST",
      body: JSON.stringify({ actor_user_id: actorUserId }),
    }),
  recordPayment: (
    bookingId: number,
    payload: { payer_user_id: number; payment_type: "advance" | "final"; method: "upi" | "cash"; upi_ref?: string }
  ) =>
    request<Booking>(`/bookings/${bookingId}/payments`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  submitReview: (
    bookingId: number,
    payload: {
      reviewer_user_id: number;
      punctuality: number;
      quality: number;
      behaviour: number;
      coordination: number;
      comment: string;
    }
  ) =>
    request<Booking>(`/bookings/${bookingId}/review`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // Urgent Requests
  listUrgent: (lat?: number | null, lng?: number | null) => {
    const qs = new URLSearchParams({ status: "open" });
    if (lat != null && lng != null) {
      qs.set("lat", String(lat));
      qs.set("lng", String(lng));
    }
    return request<UrgentRequest[]>(`/urgent-requests?${qs.toString()}`);
  },
  createUrgent: (payload: any) =>
    request<{ id: number; notified_count: number; status: string }>("/urgent-requests", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  claimUrgent: (urgentId: number, payload: { target_type: "team" | "worker"; target_id: number; actor_user_id: number }) =>
    request<Booking>(`/urgent-requests/${urgentId}/claim`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // Notifications & Welfare
  getNotifications: (userId: number) => request<NotificationItem[]>(`/notifications/${userId}`),
  markNotificationRead: (notifId: number) =>
    request<{ status: string }>(`/notifications/${notifId}/read`, { method: "POST" }),
  markAllNotificationsRead: (userId: number) =>
    request<{ status: string }>(`/notifications/user/${userId}/read-all`, { method: "POST" }),
  getWelfareSummary: (userId: number) => request<any>(`/welfare/summary/${userId}`),
  createComplaint: (payload: {
    reporter_user_id: number;
    category: string;
    description: string;
    booking_id?: number;
  }) => request<any>("/complaints", { method: "POST", body: JSON.stringify(payload) }),

  // Admin
  getAdminOverview: () => request<any>("/admin/overview"),
  getAdminUsers: () => request<any[]>("/admin/users"),
  verifyUser: (userId: number, verified: boolean) =>
    request<any>(`/admin/users/${userId}/verify?verified=${verified}`, { method: "POST" }),
  toggleUserActive: (userId: number, active: boolean) =>
    request<any>(`/admin/users/${userId}/active?active=${active}`, { method: "POST" }),
  getAdminComplaints: () => request<any[]>("/admin/complaints"),
  updateComplaint: (complaintId: number, status: string, admin_notes: string) =>
    request<any>(`/admin/complaints/${complaintId}`, {
      method: "PATCH",
      body: JSON.stringify({ status, admin_notes }),
    }),
};
