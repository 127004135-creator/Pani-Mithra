import React, { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  Calendar,
  Check,
  IndianRupee,
  MapPin,
  Plus,
  Trash2,
  User as UserIcon,
  Users,
  Wallet,
} from "lucide-react";
import { api, cacheLoad, cacheSave } from "../api";
import { t } from "../i18n";
import type { AvailabilityRecord, Booking, Lang, Skill, UrgentRequest, User } from "../types";
import { ModalDialog } from "./ModalDialog";

interface WorkerTeamWorkspaceProps {
  user: User;
  lang: Lang;
  skills: Skill[];
  onRefreshNotifications: () => void;
}

function next14Days(): string[] {
  const days: string[] = [];
  const base = new Date();
  for (let i = 0; i < 14; i++) {
    const d = new Date(base);
    d.setDate(base.getDate() + i);
    days.push(d.toISOString().slice(0, 10));
  }
  return days;
}

export function WorkerTeamWorkspace({ user, lang, skills, onRefreshNotifications }: WorkerTeamWorkspaceProps) {
  const isLeader = user.role === "team_leader";
  const ownerType: "team" | "worker" = isLeader ? "team" : "worker";
  const ownerId = isLeader ? user.team_ids[0] : user.worker_id;

  const [activeTab, setActiveTab] = useState<"requests" | "calendar" | "profile" | "welfare">("requests");
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [urgentList, setUrgentList] = useState<UrgentRequest[]>([]);
  const [availability, setAvailability] = useState<AvailabilityRecord[]>([]);
  const [profile, setProfile] = useState<any | null>(null);
  const [welfare, setWelfare] = useState<any | null>(null);
  const [feedback, setFeedback] = useState<{ type: "ok" | "err"; msg: string } | null>(null);

  // Calendar edit dialog
  const [editDate, setEditDate] = useState<string | null>(null);
  const [editStatus, setEditStatus] = useState<"available" | "partially_available" | "unavailable">("available");
  const [editSlots, setEditSlots] = useState(1);
  const [editNotes, setEditNotes] = useState("");

  // Team member quick add
  const [newMemberName, setNewMemberName] = useState("");
  const [newMemberPhone, setNewMemberPhone] = useState("");
  const [newMemberSkill, setNewMemberSkill] = useState("Harvesting");

  // Grievance form
  const [grievanceCat, setGrievanceCat] = useState("Payment Dispute");
  const [grievanceDesc, setGrievanceDesc] = useState("");

  const loadAll = useCallback(async () => {
    if (!ownerId) return;
    try {
      const [bk, av, prof, urg, welf] = await Promise.all([
        api.getBookings(isLeader ? { team_id: ownerId } : { worker_id: ownerId }),
        api.getAvailability(ownerType, ownerId),
        isLeader ? api.getTeam(ownerId) : api.getWorker(ownerId),
        api.listUrgent(user.lat, user.lng),
        api.getWelfareSummary(user.id),
      ]);
      setBookings(bk);
      setAvailability(av);
      setProfile(prof);
      setUrgentList(urg);
      setWelfare(welf);
      cacheSave(`wt_avail_${ownerType}_${ownerId}`, av);
      cacheSave(`wt_prof_${ownerType}_${ownerId}`, prof);
    } catch {
      const av = cacheLoad<AvailabilityRecord[]>(`wt_avail_${ownerType}_${ownerId}`);
      const prof = cacheLoad<any>(`wt_prof_${ownerType}_${ownerId}`);
      if (av) setAvailability(av);
      if (prof) setProfile(prof);
    }
  }, [ownerId, isLeader, ownerType, user.id, user.lat, user.lng]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleAccept = async (b: Booking) => {
    try {
      await api.acceptBooking(b.id, user.id);
      setFeedback({
        type: "ok",
        msg:
          lang === "te"
            ? "బుకింగ్ ఆమోదించబడింది! క్యాలెండర్ స్లాట్లు లాక్ చేయబడ్డాయి."
            : "Booking accepted! Calendar slots locked to prevent double-booking.",
      });
      await loadAll();
      onRefreshNotifications();
    } catch (err: any) {
      setFeedback({ type: "err", msg: err.message });
    }
  };

  const handleReject = async (b: Booking) => {
    try {
      await api.rejectBooking(b.id, user.id, "Schedule full");
      await loadAll();
      onRefreshNotifications();
    } catch (err: any) {
      setFeedback({ type: "err", msg: err.message });
    }
  };

  const handleComplete = async (b: Booking) => {
    try {
      await api.completeBooking(b.id, user.id);
      setFeedback({
        type: "ok",
        msg: lang === "te" ? "పని పూర్తయినట్లు నమోదైంది!" : "Work marked as completed!",
      });
      await loadAll();
      onRefreshNotifications();
    } catch (err: any) {
      setFeedback({ type: "err", msg: err.message });
    }
  };

  const handleClaimUrgent = async (u: UrgentRequest) => {
    if (!ownerId) return;
    try {
      await api.claimUrgent(u.id, {
        target_type: ownerType,
        target_id: ownerId,
        actor_user_id: user.id,
      });
      setFeedback({
        type: "ok",
        msg: lang === "te" ? "తక్షణ పనిని మీరు పొందారు! బుకింగ్ ఖరారైంది." : "Urgent work claimed! Booking is now confirmed.",
      });
      await loadAll();
      onRefreshNotifications();
    } catch (err: any) {
      setFeedback({ type: "err", msg: err.message });
    }
  };

  const openDateEditor = (dateStr: string) => {
    const existing = availability.find((a) => a.date === dateStr);
    const maxCap = isLeader ? profile?.team_size ?? 10 : 1;
    setEditDate(dateStr);
    setEditStatus(
      existing && existing.status !== "booked"
        ? existing.status
        : "available"
    );
    setEditSlots(existing ? existing.available_slots : maxCap);
    setEditNotes(existing?.notes ?? "");
  };

  const handleSaveAvailability = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editDate || !ownerId) return;
    try {
      await api.upsertAvailability({
        owner_type: ownerType,
        owner_id: ownerId,
        date: editDate,
        status: editStatus,
        available_slots: editStatus === "unavailable" ? 0 : editSlots,
        total_slots: isLeader ? profile?.team_size : 1,
        notes: editNotes,
      });
      setEditDate(null);
      setFeedback({
        type: "ok",
        msg: lang === "te" ? "క్యాలెండర్ అందుబాటు నవీకరించబడింది!" : "Availability calendar updated!",
      });
      await loadAll();
    } catch (err: any) {
      setFeedback({ type: "err", msg: err.message });
    }
  };

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!profile || !ownerId) return;
    try {
      const skillIds = (profile.skills || []).map((s: Skill) => s.id);
      if (isLeader) {
        await api.updateTeam(ownerId, {
          team_name: profile.team_name,
          description: profile.description,
          team_size: Number(profile.team_size),
          daily_wage_per_worker: Number(profile.daily_wage_per_worker),
          working_hours: profile.working_hours,
          has_transport: Boolean(profile.has_transport),
          available_locations: profile.available_locations,
          village: profile.village,
          mandal: profile.mandal,
          district: profile.district,
          languages_spoken: profile.languages_spoken,
          experience_years: Number(profile.experience_years),
          skill_ids: skillIds,
        });
      } else {
        await api.updateWorker(ownerId, {
          bio: profile.bio,
          experience_years: Number(profile.experience_years),
          expected_daily_wage: Number(profile.expected_daily_wage),
          preferred_distance_km: Number(profile.preferred_distance_km),
          working_hours: profile.working_hours,
          has_transport: Boolean(profile.has_transport),
          languages_spoken: profile.languages_spoken,
          emergency_contact: profile.emergency_contact,
          is_independent: Boolean(profile.is_independent),
          skill_ids: skillIds,
        });
      }
      setFeedback({ type: "ok", msg: lang === "te" ? "ప్రొఫైల్ సేవ్ చేయబడింది!" : "Profile saved successfully!" });
      await loadAll();
    } catch (err: any) {
      setFeedback({ type: "err", msg: err.message });
    }
  };

  const toggleSkill = (skill: Skill) => {
    if (!profile) return;
    const current: Skill[] = profile.skills || [];
    const exists = current.some((s) => s.id === skill.id);
    const updated = exists ? current.filter((s) => s.id !== skill.id) : [...current, skill];
    setProfile({ ...profile, skills: updated });
  };

  const handleAddMember = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!ownerId || !newMemberName.trim()) return;
    try {
      await api.addTeamMember(ownerId, {
        member_name: newMemberName.trim(),
        member_phone: newMemberPhone.trim(),
        primary_skill: newMemberSkill,
      });
      setNewMemberName("");
      setNewMemberPhone("");
      await loadAll();
    } catch (err: any) {
      setFeedback({ type: "err", msg: err.message });
    }
  };

  const handleRemoveMember = async (memberId: number) => {
    if (!ownerId) return;
    await api.removeTeamMember(ownerId, memberId);
    await loadAll();
  };

  const handleGrievance = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.createComplaint({
        reporter_user_id: user.id,
        category: grievanceCat,
        description: grievanceDesc,
      });
      setGrievanceDesc("");
      setFeedback({
        type: "ok",
        msg: lang === "te" ? "ఫిర్యాదు అడ్మిన్‌కు పంపబడింది." : "Grievance submitted to village coordinator.",
      });
    } catch (err: any) {
      setFeedback({ type: "err", msg: err.message });
    }
  };

  const days = next14Days();
  const maxCapacity = isLeader ? profile?.team_size ?? 10 : 1;

  return (
    <div className="pm-workspace">
      {feedback && (
        <div
          className={`pm-alert ${feedback.type === "ok" ? "pm-alert-ok" : "pm-alert-error"}`}
          role="status"
          aria-live="polite"
        >
          <span>{feedback.msg}</span>
          <button type="button" className="pm-link-btn" onClick={() => setFeedback(null)}>
            ×
          </button>
        </div>
      )}

      <div className="pm-tabs" role="tablist" aria-label="Worker sections">
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "requests"}
          className="pm-tab"
          onClick={() => setActiveTab("requests")}
        >
          <AlertTriangle size={18} aria-hidden="true" />
          <span>{t(lang, "tabRequests")}</span>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "calendar"}
          className="pm-tab"
          onClick={() => setActiveTab("calendar")}
        >
          <Calendar size={18} aria-hidden="true" />
          <span>{t(lang, "tabCalendar")}</span>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "profile"}
          className="pm-tab"
          onClick={() => setActiveTab("profile")}
        >
          {isLeader ? <Users size={18} aria-hidden="true" /> : <UserIcon size={18} aria-hidden="true" />}
          <span>{t(lang, "tabProfile")}</span>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "welfare"}
          className="pm-tab"
          onClick={() => setActiveTab("welfare")}
        >
          <Wallet size={18} aria-hidden="true" />
          <span>{t(lang, "tabWelfare")}</span>
        </button>
      </div>

      {/* TAB 1: BOOKING REQUESTS & NEARBY URGENT ALERTS */}
      {activeTab === "requests" && (
        <div className="pm-grid-2">
          <section className="pm-stack-sm">
            <h2 className="pm-section-heading">
              {lang === "te" ? "రైతుల బుకింగ్ అభ్యర్థనలు" : "Farmer Booking Requests & Schedule"}
            </h2>
            {bookings.map((b) => (
              <article key={b.id} className="pm-card pm-booking-card">
                <div className="pm-booking-head">
                  <div>
                    <span className={`pm-status pm-status-${b.status}`}>{b.status.replace("_", " ").toUpperCase()}</span>
                    <h3>
                      {b.farmer_name} · {b.workers_required} {lang === "te" ? "మంది" : "worker(s)"}
                    </h3>
                    <p className="pm-muted">
                      {b.work_date} ({b.work_time}) · {b.skill ? (lang === "te" ? b.skill.name_te : b.skill.name_en) : ""}
                    </p>
                  </div>
                  <div className="pm-wage-box">
                    <strong>₹{b.total_estimated_wage}</strong>
                    <small>Adv: ₹{b.advance_amount}</small>
                  </div>
                </div>
                <p className="pm-muted">
                  <MapPin size={14} aria-hidden="true" /> {b.village} ·{" "}
                  {b.exact_location_shared ? `${b.exact_address} (${b.farmer_phone})` : "Exact address revealed on accept"}
                </p>
                {b.notes && <p>{b.notes}</p>}
                <div className="pm-btn-row">
                  {b.status === "pending" && (
                    <>
                      <button type="button" className="pm-btn pm-btn-primary pm-btn-sm" onClick={() => handleAccept(b)}>
                        <Check size={16} aria-hidden="true" /> {t(lang, "acceptBtn")}
                      </button>
                      <button type="button" className="pm-btn pm-btn-secondary pm-btn-sm" onClick={() => handleReject(b)}>
                        {t(lang, "rejectBtn")}
                      </button>
                    </>
                  )}
                  {["accepted", "advance_paid", "in_progress"].includes(b.status) && (
                    <button type="button" className="pm-btn pm-btn-primary pm-btn-sm" onClick={() => handleComplete(b)}>
                      {t(lang, "markCompleteBtn")}
                    </button>
                  )}
                </div>
              </article>
            ))}
            {bookings.length === 0 && (
              <div className="pm-card">
                <p className="pm-muted">No booking requests yet.</p>
              </div>
            )}
          </section>

          <section className="pm-stack-sm">
            <h2 className="pm-section-heading">
              {lang === "te" ? "దగ్గరలోని తక్షణ పని అవకాశాలు" : "Nearby Urgent Work Opportunities"}
            </h2>
            {urgentList.map((u) => {
              const canClaim = isLeader ? (profile?.team_size ?? 0) >= u.workers_required : u.workers_required === 1;
              return (
                <article key={u.id} className="pm-card pm-urgent-item">
                  <div className="pm-badge-row">
                    <span className="pm-badge pm-badge-red">URGENT</span>
                    <span className="pm-badge pm-badge-amber">
                      {u.distance_km != null ? `${u.distance_km} km away` : `Within ${u.radius_km} km`}
                    </span>
                  </div>
                  <h3>
                    {u.skill ? (lang === "te" ? u.skill.name_te : u.skill.name_en) : "Farm Work"} · {u.workers_required}{" "}
                    worker(s)
                  </h3>
                  <p className="pm-muted">
                    {u.village} · {u.work_date} at {u.work_time} · <strong>₹{u.wage_per_worker}/day</strong>
                  </p>
                  {u.notes && <p>{u.notes}</p>}
                  {canClaim ? (
                    <button
                      type="button"
                      className="pm-btn pm-btn-urgent pm-btn-sm"
                      onClick={() => handleClaimUrgent(u)}
                    >
                      {lang === "te" ? "ఈ పనిని తీసుకోండి" : "Accept Urgent Work"}
                    </button>
                  ) : (
                    <p className="pm-muted">Requires {u.workers_required} workers (team capacity needed).</p>
                  )}
                </article>
              );
            })}
            {urgentList.length === 0 && (
              <div className="pm-card">
                <p className="pm-muted">No urgent alerts right now.</p>
              </div>
            )}
          </section>
        </div>
      )}

      {/* TAB 2: AVAILABILITY CALENDAR (14-DAY + PARTIAL TEAM BOOKING) */}
      {activeTab === "calendar" && (
        <section className="pm-card">
          <h2 className="pm-card-title">{t(lang, "calendarTitle")}</h2>
          <p className="pm-muted">{t(lang, "calendarHint")}</p>
          <div className="pm-calendar-grid">
            {days.map((d) => {
              const rec = availability.find((a) => a.date === d);
              const status = rec?.status ?? "available";
              const availSlots = rec ? rec.available_slots : maxCapacity;
              const bookedSlots = rec?.booked_slots ?? 0;
              return (
                <button
                  key={d}
                  type="button"
                  className={`pm-cal-cell pm-cal-${status}`}
                  onClick={() => openDateEditor(d)}
                >
                  <span className="pm-cal-date">{d}</span>
                  <strong className="pm-cal-status">{status.replace("_", " ")}</strong>
                  <span className="pm-cal-slots">
                    {availSlots}/{maxCapacity} open {bookedSlots > 0 ? `(${bookedSlots} booked)` : ""}
                  </span>
                </button>
              );
            })}
          </div>
        </section>
      )}

      {/* TAB 3: PROFILE & TEAM ROSTER */}
      {activeTab === "profile" && profile && (
        <div className="pm-grid-2">
          <section className="pm-card">
            <h2 className="pm-card-title">
              {isLeader
                ? lang === "te"
                  ? "బృందం వివరాలు & నైపుణ్యాలు"
                  : "Team Profile & Multi-Skills"
                : lang === "te"
                ? "స్వతంత్ర కూలీ ప్రొఫైల్"
                : "Independent Worker Profile"}
            </h2>
            <form onSubmit={handleSaveProfile} className="pm-form">
              {isLeader ? (
                <>
                  <div className="pm-field">
                    <label htmlFor="tm-name">Team Name</label>
                    <input
                      id="tm-name"
                      type="text"
                      value={profile.team_name}
                      onChange={(e) => setProfile({ ...profile, team_name: e.target.value })}
                    />
                  </div>
                  <div className="pm-grid-2">
                    <div className="pm-field">
                      <label htmlFor="tm-size">Team Size</label>
                      <input
                        id="tm-size"
                        type="number"
                        min={1}
                        max={200}
                        value={profile.team_size}
                        onChange={(e) => setProfile({ ...profile, team_size: Number(e.target.value) })}
                      />
                    </div>
                    <div className="pm-field">
                      <label htmlFor="tm-wage">Daily Wage / Worker (₹)</label>
                      <input
                        id="tm-wage"
                        type="number"
                        min={100}
                        max={5000}
                        value={profile.daily_wage_per_worker}
                        onChange={(e) => setProfile({ ...profile, daily_wage_per_worker: Number(e.target.value) })}
                      />
                    </div>
                  </div>
                  <div className="pm-field">
                    <label htmlFor="tm-locs">Available Working Locations</label>
                    <input
                      id="tm-locs"
                      type="text"
                      value={profile.available_locations}
                      onChange={(e) => setProfile({ ...profile, available_locations: e.target.value })}
                    />
                  </div>
                </>
              ) : (
                <>
                  <div className="pm-grid-2">
                    <div className="pm-field">
                      <label htmlFor="wk-wage">Expected Daily Wage (₹)</label>
                      <input
                        id="wk-wage"
                        type="number"
                        min={100}
                        max={5000}
                        value={profile.expected_daily_wage}
                        onChange={(e) => setProfile({ ...profile, expected_daily_wage: Number(e.target.value) })}
                      />
                    </div>
                    <div className="pm-field">
                      <label htmlFor="wk-dist">Preferred Working Distance (km)</label>
                      <input
                        id="wk-dist"
                        type="number"
                        min={1}
                        max={100}
                        value={profile.preferred_distance_km}
                        onChange={(e) => setProfile({ ...profile, preferred_distance_km: Number(e.target.value) })}
                      />
                    </div>
                  </div>
                  <div className="pm-field">
                    <label htmlFor="wk-emg">Optional Emergency Contact</label>
                    <input
                      id="wk-emg"
                      type="tel"
                      value={profile.emergency_contact || ""}
                      onChange={(e) => setProfile({ ...profile, emergency_contact: e.target.value })}
                    />
                  </div>
                </>
              )}

              <div className="pm-grid-2">
                <div className="pm-field">
                  <label htmlFor="wt-hours">Working Hours</label>
                  <input
                    id="wt-hours"
                    type="text"
                    value={profile.working_hours}
                    onChange={(e) => setProfile({ ...profile, working_hours: e.target.value })}
                  />
                </div>
                <div className="pm-field">
                  <label htmlFor="wt-lang">Languages Spoken</label>
                  <input
                    id="wt-lang"
                    type="text"
                    value={profile.languages_spoken}
                    onChange={(e) => setProfile({ ...profile, languages_spoken: e.target.value })}
                  />
                </div>
              </div>

              <label className="pm-checkbox-row">
                <input
                  type="checkbox"
                  checked={Boolean(profile.has_transport)}
                  onChange={(e) => setProfile({ ...profile, has_transport: e.target.checked })}
                />
                <span>{t(lang, "transportYes")}</span>
              </label>

              <fieldset className="pm-fieldset">
                <legend>{lang === "te" ? "నైపుణ్యాలు ఎంచుకోండి (బహుళ)" : "Select Skills (Multi-select)"}</legend>
                <div className="pm-skill-checks">
                  {skills.map((s) => {
                    const checked = (profile.skills || []).some((ps: Skill) => ps.id === s.id);
                    return (
                      <label key={s.id} className="pm-checkbox-row">
                        <input type="checkbox" checked={checked} onChange={() => toggleSkill(s)} />
                        <span>{lang === "te" ? s.name_te : s.name_en}</span>
                      </label>
                    );
                  })}
                </div>
              </fieldset>

              <button type="submit" className="pm-btn pm-btn-primary">
                {lang === "te" ? "ప్రొఫైల్ సేవ్ చేయండి" : "Save Profile"}
              </button>
            </form>
          </section>

          {isLeader && (
            <section className="pm-card">
              <h2 className="pm-card-title">{lang === "te" ? "బృంద సభ్యులు (Team Members)" : "Team Members Roster"}</h2>
              <p className="pm-muted">
                Members are stored independently from teams so workers can also work solo when available.
              </p>
              <form onSubmit={handleAddMember} className="pm-form">
                <div className="pm-grid-3">
                  <input
                    type="text"
                    placeholder="Member Name"
                    required
                    value={newMemberName}
                    onChange={(e) => setNewMemberName(e.target.value)}
                  />
                  <input
                    type="tel"
                    placeholder="Phone (optional)"
                    value={newMemberPhone}
                    onChange={(e) => setNewMemberPhone(e.target.value)}
                  />
                  <input
                    type="text"
                    placeholder="Primary Skill"
                    value={newMemberSkill}
                    onChange={(e) => setNewMemberSkill(e.target.value)}
                  />
                </div>
                <button type="submit" className="pm-btn pm-btn-secondary pm-btn-sm">
                  <Plus size={16} aria-hidden="true" /> Add Member
                </button>
              </form>

              <div className="pm-stack-xs">
                {(profile.members || []).map((m: any) => (
                  <div key={m.id} className="pm-member-row">
                    <div>
                      <strong>{m.member_name}</strong>
                      <small className="pm-muted">
                        {" "}
                        · {m.primary_skill} {m.member_phone ? `· ${m.member_phone}` : ""}
                      </small>
                    </div>
                    <button
                      type="button"
                      className="pm-icon-btn"
                      aria-label={`Remove ${m.member_name}`}
                      onClick={() => handleRemoveMember(m.id)}
                    >
                      <Trash2 size={16} aria-hidden="true" />
                    </button>
                  </div>
                ))}
              </div>
            </section>
          )}
        </div>
      )}

      {/* TAB 4: WORKER WELFARE & EARNINGS */}
      {activeTab === "welfare" && welfare && (
        <div className="pm-grid-2">
          <section className="pm-card">
            <h2 className="pm-card-title">
              {lang === "te" ? "ఆదాయం & ఉపాధి రికార్డు" : "Earnings & Employment Dashboard"}
            </h2>
            <div className="pm-kpi-grid">
              <div className="pm-kpi-card">
                <IndianRupee size={20} aria-hidden="true" />
                <strong>₹{welfare.total_earned}</strong>
                <span>{lang === "te" ? "మొత్తం ఆదాయం" : "Total Wages Earned"}</span>
              </div>
              <div className="pm-kpi-card">
                <Check size={20} aria-hidden="true" />
                <strong>{welfare.completed_bookings}</strong>
                <span>{lang === "te" ? "పూర్తయిన పనులు" : "Completed Bookings"}</span>
              </div>
              <div className="pm-kpi-card">
                <Users size={20} aria-hidden="true" />
                <strong>{welfare.total_worker_days}</strong>
                <span>{lang === "te" ? "ఉపాధి దినాలు" : "Worker Days Employed"}</span>
              </div>
            </div>

            <h3 className="pm-section-heading">Digital Payment History</h3>
            <div className="pm-stack-xs">
              {welfare.payment_history.map((p: any) => (
                <div key={p.id} className="pm-member-row">
                  <span>
                    Booking #{p.booking_id} · {p.payment_type.toUpperCase()} ({p.method.toUpperCase()})
                  </span>
                  <strong>₹{p.amount}</strong>
                </div>
              ))}
              {welfare.payment_history.length === 0 && <p className="pm-muted">No confirmed payments yet.</p>}
            </div>
          </section>

          <section className="pm-card">
            <h2 className="pm-card-title">
              {lang === "te" ? "కూలీ ఫిర్యాదు / సహాయ కేంద్రం" : "Worker Grievance & Support"}
            </h2>
            <form onSubmit={handleGrievance} className="pm-form">
              <div className="pm-field">
                <label htmlFor="grv-cat">Category</label>
                <select id="grv-cat" value={grievanceCat} onChange={(e) => setGrievanceCat(e.target.value)}>
                  <option value="Payment Dispute">Payment / Wage Dispute</option>
                  <option value="Workplace Safety">Workplace Safety</option>
                  <option value="Booking Cancellation">Booking Cancellation Issue</option>
                  <option value="Other">Other Support</option>
                </select>
              </div>
              <div className="pm-field">
                <label htmlFor="grv-desc">Describe the issue</label>
                <textarea
                  id="grv-desc"
                  rows={3}
                  required
                  value={grievanceDesc}
                  onChange={(e) => setGrievanceDesc(e.target.value)}
                />
              </div>
              <button type="submit" className="pm-btn pm-btn-primary">
                Submit Grievance
              </button>
            </form>
          </section>
        </div>
      )}

      {/* CALENDAR DATE EDIT MODAL */}
      <ModalDialog
        open={editDate !== null}
        title={editDate ? `Schedule for ${editDate}` : "Schedule"}
        onClose={() => setEditDate(null)}
      >
        <form onSubmit={handleSaveAvailability} className="pm-form">
          <div className="pm-field">
            <label htmlFor="av-status">Availability Status</label>
            <select
              id="av-status"
              value={editStatus}
              onChange={(e) => {
                const val = e.target.value as any;
                setEditStatus(val);
                if (val === "available") setEditSlots(maxCapacity);
                if (val === "unavailable") setEditSlots(0);
              }}
            >
              <option value="available">Available (Full Capacity)</option>
              {isLeader && <option value="partially_available">Partially Available (Group Split)</option>}
              <option value="unavailable">Unavailable</option>
            </select>
          </div>

          {isLeader && editStatus !== "unavailable" && (
            <div className="pm-field">
              <label htmlFor="av-slots">Available Workers (out of {maxCapacity})</label>
              <input
                id="av-slots"
                type="number"
                min={1}
                max={maxCapacity}
                value={editSlots}
                onChange={(e) => setEditSlots(Number(e.target.value))}
              />
            </div>
          )}

          <div className="pm-field">
            <label htmlFor="av-notes">Notes</label>
            <input
              id="av-notes"
              type="text"
              placeholder="e.g. 8 members free for morning shift"
              value={editNotes}
              onChange={(e) => setEditNotes(e.target.value)}
            />
          </div>

          <div className="pm-btn-row">
            <button type="button" className="pm-btn pm-btn-secondary" onClick={() => setEditDate(null)}>
              {t(lang, "cancel")}
            </button>
            <button type="submit" className="pm-btn pm-btn-primary">
              Save Calendar Slot
            </button>
          </div>
        </form>
      </ModalDialog>
    </div>
  );
}
