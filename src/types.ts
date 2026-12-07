export type Role = "farmer" | "team_leader" | "worker" | "admin";
export type Lang = "te" | "en";

export interface Skill {
  id: number;
  slug: string;
  name_en: string;
  name_te: string;
  category: string;
  icon: string;
}

export interface User {
  id: number;
  phone: string;
  name: string;
  role: Role;
  language: Lang;
  village: string;
  mandal: string;
  district: string;
  lat: number | null;
  lng: number | null;
  profile_photo?: string | null;
  is_verified: boolean;
  is_active: boolean;
  farmer_id: number | null;
  worker_id: number | null;
  team_ids: number[];
}

export interface DiscoveryItem {
  entity_type: "team" | "worker";
  id: number;
  user_id: number;
  name: string;
  leader_name?: string | null;
  phone_masked: string;
  village: string;
  mandal: string;
  district: string;
  approx_lat: number | null;
  approx_lng: number | null;
  distance_km: number | null;
  daily_wage_per_worker: number;
  working_hours: string;
  has_transport: boolean;
  languages_spoken: string;
  experience_years: number;
  is_verified: boolean;
  avg_rating: number;
  total_reviews: number;
  total_slots: number;
  available_slots_on_date: number;
  availability_status: string;
  skills: Skill[];
  fair_score: number;
  is_new_talent: boolean;
  description: string;
}

export interface BookingPayment {
  id: number;
  payment_type: "advance" | "final" | "refund";
  amount: number;
  method: string;
  upi_ref: string;
  status: string;
  notes: string;
  created_at: string;
}

export interface BookingReview {
  id: number;
  punctuality: number;
  quality: number;
  behaviour: number;
  coordination: number;
  overall: number;
  comment: string;
  is_verified_booking: boolean;
}

export interface Booking {
  id: number;
  farmer_id: number;
  farmer_user_id: number | null;
  farmer_name: string;
  farmer_phone: string;
  target_type: "team" | "worker";
  team_id: number | null;
  worker_id: number | null;
  target_name: string;
  target_user_id: number | null;
  target_phone: string;
  skill: Skill | null;
  work_date: string;
  work_time: string;
  workers_required: number;
  village: string;
  mandal: string;
  district: string;
  exact_location_shared: boolean;
  exact_address: string;
  farm_lat: number | null;
  farm_lng: number | null;
  daily_wage_per_worker: number;
  total_estimated_wage: number;
  advance_percentage: number;
  advance_amount: number;
  remaining_amount: number;
  is_urgent: boolean;
  status: string;
  cancellation_reason: string;
  cancelled_by: string;
  notes: string;
  created_at: string;
  members: Array<{
    id: number;
    member_name: string;
    daily_wage: number;
    attendance_status: string;
  }>;
  payments: BookingPayment[];
  review: BookingReview | null;
}

export interface AvailabilityRecord {
  id: number;
  owner_type: "worker" | "team";
  worker_id: number | null;
  team_id: number | null;
  date: string;
  status: "available" | "partially_available" | "booked" | "unavailable";
  total_slots: number;
  available_slots: number;
  booked_slots: number;
  notes: string;
}

export interface UrgentRequest {
  id: number;
  farmer_id: number;
  farmer_name: string;
  skill: Skill | null;
  workers_required: number;
  work_date: string;
  work_time: string;
  radius_km: number;
  wage_per_worker: number;
  village: string;
  mandal: string;
  district: string;
  distance_km: number | null;
  notes: string;
  status: string;
  claimed_by_booking_id: number | null;
  created_at: string;
}

export interface NotificationItem {
  id: number;
  user_id: number;
  type: string;
  title_en: string;
  title_te: string;
  message_en: string;
  message_te: string;
  related_booking_id: number | null;
  channel: string;
  is_read: boolean;
  created_at: string;
}
