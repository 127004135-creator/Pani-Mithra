import React, { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  Calendar,
  CheckCircle2,
  CreditCard,
  List,
  MapPin,
  Mic,
  ShieldCheck,
  Sparkles,
  Star,
  Truck,
  Users,
} from "lucide-react";
import { api, cacheLoad, cacheSave } from "../api";
import { t } from "../i18n";
import type { Booking, DiscoveryItem, Lang, Skill, UrgentRequest, User } from "../types";
import { parseVoiceWorkNeed } from "../utils/voiceParser";
import { ModalDialog } from "./ModalDialog";
import { NearbyMap } from "./NearbyMap";
import { SkillIcon } from "./SkillIcon";

interface FarmerWorkspaceProps {
  user: User;
  lang: Lang;
  skills: Skill[];
  onRefreshNotifications: () => void;
}

function getDefaultDate(offsetDays = 1): string {
  const d = new Date();
  d.setDate(d.getDate() + offsetDays);
  return d.toISOString().slice(0, 10);
}

export function FarmerWorkspace({ user, lang, skills, onRefreshNotifications }: FarmerWorkspaceProps) {
  const [activeTab, setActiveTab] = useState<"discover" | "urgent" | "bookings">("discover");

  // Discovery Filters
  const [workDate, setWorkDate] = useState(getDefaultDate(1));
  const [workersRequired, setWorkersRequired] = useState(1);
  const [selectedSkillId, setSelectedSkillId] = useState<number | undefined>(undefined);
  const [maxDistanceKm, setMaxDistanceKm] = useState(20);
  const [entityType, setEntityType] = useState<string>("");
  const [sortBy, setSortBy] = useState("fair");
  const [viewMode, setViewMode] = useState<"list" | "map">("list");

  const [items, setItems] = useState<DiscoveryItem[]>([]);
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [urgentList, setUrgentList] = useState<UrgentRequest[]>([]);
  const [loading, setLoading] = useState(false);
  const [feedback, setFeedback] = useState<{ type: "ok" | "err"; msg: string } | null>(null);

  // Voice assistant state
  const [voiceListening, setVoiceListening] = useState(false);
  const [voiceTranscript, setVoiceTranscript] = useState("");

  // Booking Dialog state
  const [bookingTarget, setBookingTarget] = useState<DiscoveryItem | null>(null);
  const [bookingWorkers, setBookingWorkers] = useState(1);
  const [exactAddress, setExactAddress] = useState("");
  const [bookingNotes, setBookingNotes] = useState("");

  // Profile/Reviews Dialog state
  const [detailData, setDetailData] = useState<any | null>(null);

  // Payment Dialog state
  const [paymentModal, setPaymentModal] = useState<{ booking: Booking; type: "advance" | "final" } | null>(null);
  const [upiRef, setUpiRef] = useState("");

  // Review Dialog state
  const [reviewBooking, setReviewBooking] = useState<Booking | null>(null);
  const [ratings, setRatings] = useState({ punctuality: 5, quality: 5, behaviour: 5, coordination: 5 });
  const [reviewComment, setReviewComment] = useState("");

  // Urgent Form state
  const [urgentSkillId, setUrgentSkillId] = useState<number>(1);
  const [urgentWorkers, setUrgentWorkers] = useState(8);
  const [urgentDate, setUrgentDate] = useState(getDefaultDate(1));
  const [urgentTime, setUrgentTime] = useState("07:00 AM");
  const [urgentRadius, setUrgentRadius] = useState(10);
  const [urgentWage, setUrgentWage] = useState(550);
  const [urgentNotes, setUrgentNotes] = useState("");

  const farmerLat = user.lat ?? 16.365;
  const farmerLng = user.lng ?? 80.845;

  const loadDiscovery = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.discover({
        work_date: workDate,
        skill_id: selectedSkillId,
        workers_required: workersRequired,
        max_distance_km: maxDistanceKm,
        entity_type: entityType || undefined,
        farmer_lat: farmerLat,
        farmer_lng: farmerLng,
        sort_by: sortBy,
      });
      setItems(data);
      cacheSave("discovery", data);
    } catch {
      const cached = cacheLoad<DiscoveryItem[]>("discovery");
      if (cached) setItems(cached);
    } finally {
      setLoading(false);
    }
  }, [workDate, selectedSkillId, workersRequired, maxDistanceKm, entityType, farmerLat, farmerLng, sortBy]);

  const loadBookings = useCallback(async () => {
    if (!user.farmer_id) return;
    try {
      const data = await api.getBookings({ farmer_id: user.farmer_id });
      setBookings(data);
      cacheSave(`farmer_bookings_${user.farmer_id}`, data);
    } catch {
      const cached = cacheLoad<Booking[]>(`farmer_bookings_${user.farmer_id}`);
      if (cached) setBookings(cached);
    }
  }, [user.farmer_id]);

  const loadUrgent = useCallback(async () => {
    try {
      const data = await api.listUrgent(farmerLat, farmerLng);
      setUrgentList(data);
    } catch {
      // ignore offline
    }
  }, [farmerLat, farmerLng]);

  useEffect(() => {
    loadDiscovery();
  }, [loadDiscovery]);

  useEffect(() => {
    loadBookings();
    loadUrgent();
  }, [loadBookings, loadUrgent]);

  const applyVoiceText = (spoken: string) => {
    setVoiceTranscript(spoken);
    const parsed = parseVoiceWorkNeed(spoken, skills);
    if (parsed.workersRequired) setWorkersRequired(parsed.workersRequired);
    if (parsed.workDate) setWorkDate(parsed.workDate);
    if (parsed.skillId) setSelectedSkillId(parsed.skillId);
    setFeedback({
      type: "ok",
      msg:
        lang === "te"
          ? `వాయిస్ అర్థమైంది: ${parsed.workersRequired ?? workersRequired} మంది కూలీలు · ${parsed.workDate ?? workDate}`
          : `Voice parsed: ${parsed.workersRequired ?? workersRequired} worker(s) on ${parsed.workDate ?? workDate}`,
    });
  };

  const handleVoiceMic = () => {
    const SpeechRec = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRec) {
      applyVoiceText(lang === "te" ? "నాకు రేపు 8 మంది కూలీలు వరి కోతకు కావాలి" : "Need 6 workers for weed removal tomorrow");
      return;
    }
    const rec = new SpeechRec();
    rec.lang = lang === "te" ? "te-IN" : "en-IN";
    rec.interimResults = false;
    setVoiceListening(true);
    rec.onresult = (ev: any) => {
      const transcript = ev.results?.[0]?.[0]?.transcript || "";
      setVoiceListening(false);
      if (transcript) applyVoiceText(transcript);
    };
    rec.onerror = () => {
      setVoiceListening(false);
    };
    rec.onend = () => setVoiceListening(false);
    rec.start();
  };

  const openBookDialog = (item: DiscoveryItem) => {
    setBookingTarget(item);
    const defaultCount = item.entity_type === "worker" ? 1 : Math.min(Math.max(1, workersRequired), item.available_slots_on_date);
    setBookingWorkers(defaultCount);
    setExactAddress(`Survey Plot near ${user.village} Main Canal`);
    setBookingNotes("");
  };

  const openDetails = async (item: DiscoveryItem) => {
    try {
      const data =
        item.entity_type === "team" ? await api.getTeam(item.id) : await api.getWorker(item.id);
      setDetailData({ ...data, entity_type: item.entity_type });
    } catch (err: any) {
      setFeedback({ type: "err", msg: err.message });
    }
  };

  const handleCreateBooking = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!bookingTarget || !user.farmer_id) return;
    try {
      await api.createBooking({
        farmer_id: user.farmer_id,
        target_type: bookingTarget.entity_type,
        target_id: bookingTarget.id,
        skill_id: selectedSkillId ?? bookingTarget.skills[0]?.id,
        work_date: workDate,
        workers_required: bookingWorkers,
        village: user.village,
        mandal: user.mandal,
        district: user.district,
        farm_lat: farmerLat,
        farm_lng: farmerLng,
        exact_address: exactAddress,
        notes: bookingNotes,
      });
      setBookingTarget(null);
      setFeedback({
        type: "ok",
        msg: lang === "te" ? "బుకింగ్ అభ్యర్థన పంపబడింది!" : "Booking request sent to worker/team leader!",
      });
      await Promise.all([loadBookings(), loadDiscovery()]);
      onRefreshNotifications();
      setActiveTab("bookings");
    } catch (err: any) {
      setFeedback({ type: "err", msg: err.message });
    }
  };

  const handlePayment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!paymentModal) return;
    try {
      await api.recordPayment(paymentModal.booking.id, {
        payer_user_id: user.id,
        payment_type: paymentModal.type,
        method: "upi",
        upi_ref: upiRef || undefined,
      });
      setPaymentModal(null);
      setUpiRef("");
      setFeedback({
        type: "ok",
        msg: lang === "te" ? "UPI చెల్లింపు విజయవంతంగా నమోదైంది!" : "UPI payment confirmed and recorded!",
      });
      await loadBookings();
      onRefreshNotifications();
    } catch (err: any) {
      setFeedback({ type: "err", msg: err.message });
    }
  };

  const handleCancelBooking = async (b: Booking) => {
    try {
      await api.cancelBooking(b.id, user.id, "Cancelled by farmer");
      setFeedback({
        type: "ok",
        msg:
          lang === "te"
            ? "బుకింగ్ రద్దు చేయబడింది. అడ్వాన్స్ చెల్లించి ఉంటే రిఫండ్ నమోదైంది."
            : "Booking cancelled. Calendar slots released and any advance payment queued for refund.",
      });
      await Promise.all([loadBookings(), loadDiscovery()]);
      onRefreshNotifications();
    } catch (err: any) {
      setFeedback({ type: "err", msg: err.message });
    }
  };

  const handleSubmitReview = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!reviewBooking) return;
    try {
      await api.submitReview(reviewBooking.id, {
        reviewer_user_id: user.id,
        ...ratings,
        comment: reviewComment,
      });
      setReviewBooking(null);
      setReviewComment("");
      setFeedback({
        type: "ok",
        msg: lang === "te" ? "ధృవీకరించబడిన రివ్యూ నమోదైంది!" : "Verified farmer review published!",
      });
      await Promise.all([loadBookings(), loadDiscovery()]);
    } catch (err: any) {
      setFeedback({ type: "err", msg: err.message });
    }
  };

  const handleCreateUrgent = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user.farmer_id) return;
    try {
      const res = await api.createUrgent({
        farmer_id: user.farmer_id,
        skill_id: urgentSkillId,
        workers_required: urgentWorkers,
        work_date: urgentDate,
        work_time: urgentTime,
        radius_km: urgentRadius,
        wage_per_worker: urgentWage,
        village: user.village,
        mandal: user.mandal,
        district: user.district,
        lat: farmerLat,
        lng: farmerLng,
        notes: urgentNotes,
      });
      setUrgentNotes("");
      setFeedback({
        type: "ok",
        msg:
          lang === "te"
            ? `తక్షణ పని అలర్ట్ ${res.notified_count} మంది దగ్గరలోని కూలీలకు పంపబడింది!`
            : `Urgent alert sent immediately to ${res.notified_count} nearby worker/team leaders!`,
      });
      await loadUrgent();
    } catch (err: any) {
      setFeedback({ type: "err", msg: err.message });
    }
  };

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

      {/* Navigation Tabs */}
      <div className="pm-tabs" role="tablist" aria-label="Farmer sections">
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "discover"}
          className="pm-tab"
          onClick={() => setActiveTab("discover")}
        >
          <Users size={18} aria-hidden="true" />
          <span>{t(lang, "tabDiscover")}</span>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "urgent"}
          className="pm-tab"
          onClick={() => setActiveTab("urgent")}
        >
          <AlertTriangle size={18} aria-hidden="true" />
          <span>{t(lang, "tabUrgent")}</span>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "bookings"}
          className="pm-tab"
          onClick={() => setActiveTab("bookings")}
        >
          <Calendar size={18} aria-hidden="true" />
          <span>
            {t(lang, "tabBookings")} ({bookings.length})
          </span>
        </button>
      </div>

      {/* TAB 1: DISCOVER WORKERS & TEAMS */}
      {activeTab === "discover" && (
        <div className="pm-stack">
          {/* Voice-assisted requirement helper (Section 5C & 5D) */}
          <section className="pm-card pm-voice-card">
            <div className="pm-voice-row">
              <div>
                <h2 className="pm-card-title">{t(lang, "voiceSearchTitle")}</h2>
                <p className="pm-muted">
                  {voiceListening
                    ? t(lang, "voiceListening")
                    : voiceTranscript || t(lang, "voiceSampleTe")}
                </p>
              </div>
              <button
                type="button"
                className={`pm-btn ${voiceListening ? "pm-btn-urgent" : "pm-btn-primary"}`}
                onClick={handleVoiceMic}
              >
                <Mic size={20} aria-hidden="true" />
                <span>{voiceListening ? t(lang, "voiceListening") : t(lang, "voiceMicBtn")}</span>
              </button>
            </div>
            <div className="pm-chip-row">
              <button
                type="button"
                className="pm-chip-btn"
                onClick={() => applyVoiceText("నాకు రేపు 8 మంది కూలీలు వరి కోతకు కావాలి")}
              >
                {t(lang, "voiceSampleTe")}
              </button>
              <button
                type="button"
                className="pm-chip-btn"
                onClick={() => applyVoiceText("Need 6 workers for weed removal tomorrow")}
              >
                {t(lang, "voiceSampleEn")}
              </button>
            </div>
          </section>

          {/* Module 2: Skill-based worker classification */}
          <section className="pm-card">
            <div className="pm-skill-grid" role="group" aria-label={t(lang, "allSkills")}>
              <button
                type="button"
                className={`pm-skill-pill ${selectedSkillId === undefined ? "is-active" : ""}`}
                onClick={() => setSelectedSkillId(undefined)}
              >
                <Sparkles size={18} aria-hidden="true" />
                <span>{t(lang, "allSkills")}</span>
              </button>
              {skills.map((s) => (
                <button
                  key={s.id}
                  type="button"
                  className={`pm-skill-pill ${selectedSkillId === s.id ? "is-active" : ""}`}
                  onClick={() => setSelectedSkillId(s.id === selectedSkillId ? undefined : s.id)}
                >
                  <SkillIcon icon={s.icon} size={18} />
                  <span>{lang === "te" ? s.name_te : s.name_en}</span>
                </button>
              ))}
            </div>

            <search>
              <div className="pm-filter-bar">
                <div className="pm-field">
                  <label htmlFor="flt-date">{t(lang, "workDate")}</label>
                  <input
                    id="flt-date"
                    type="date"
                    value={workDate}
                    onChange={(e) => setWorkDate(e.target.value)}
                  />
                </div>
                <div className="pm-field">
                  <label htmlFor="flt-workers">{t(lang, "workersNeeded")}</label>
                  <input
                    id="flt-workers"
                    type="number"
                    min={1}
                    max={50}
                    value={workersRequired}
                    onChange={(e) => setWorkersRequired(Math.max(1, Number(e.target.value)))}
                  />
                </div>
                <div className="pm-field">
                  <label htmlFor="flt-dist">{t(lang, "radiusLabel")}</label>
                  <select
                    id="flt-dist"
                    value={maxDistanceKm}
                    onChange={(e) => setMaxDistanceKm(Number(e.target.value))}
                  >
                    {[5, 10, 20, 30].map((km) => (
                      <option key={km} value={km}>
                        {t(lang, "withinKm", { km })}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="pm-field">
                  <label htmlFor="flt-type">{t(lang, "workerType")}</label>
                  <select
                    id="flt-type"
                    value={entityType}
                    onChange={(e) => setEntityType(e.target.value)}
                  >
                    <option value="">{t(lang, "allTypes")}</option>
                    <option value="team">{t(lang, "teamsOnly")}</option>
                    <option value="worker">{t(lang, "workersOnly")}</option>
                  </select>
                </div>
                <div className="pm-field">
                  <label htmlFor="flt-sort">{t(lang, "sortLabel")}</label>
                  <select
                    id="flt-sort"
                    value={sortBy}
                    onChange={(e) => setSortBy(e.target.value)}
                  >
                    <option value="fair">{t(lang, "sortFair")}</option>
                    <option value="rating">{t(lang, "sortRating")}</option>
                    <option value="distance">{t(lang, "sortDistance")}</option>
                    <option value="wage">{t(lang, "sortWage")}</option>
                  </select>
                </div>
              </div>
            </search>

            <div className="pm-toolbar-between">
              <p className="pm-muted">
                {loading
                  ? "…"
                  : lang === "te"
                  ? `${items.length} అందుబాటులో ఉన్న బృందాలు / కూలీలు కనిపించారు`
                  : `${items.length} available team(s) & worker(s) matching your criteria`}
              </p>
              <div className="pm-btn-row">
                <button
                  type="button"
                  className={`pm-btn pm-btn-sm ${viewMode === "list" ? "pm-btn-primary" : "pm-btn-secondary"}`}
                  onClick={() => setViewMode("list")}
                >
                  <List size={16} aria-hidden="true" />
                  <span>{t(lang, "viewList")}</span>
                </button>
                <button
                  type="button"
                  className={`pm-btn pm-btn-sm ${viewMode === "map" ? "pm-btn-primary" : "pm-btn-secondary"}`}
                  onClick={() => setViewMode("map")}
                >
                  <MapPin size={16} aria-hidden="true" />
                  <span>{t(lang, "viewMap")}</span>
                </button>
              </div>
            </div>
          </section>

          {viewMode === "map" ? (
            <NearbyMap
              centerLat={farmerLat}
              centerLng={farmerLng}
              radiusKm={maxDistanceKm}
              items={items}
              lang={lang}
              onSelectItem={openBookDialog}
            />
          ) : (
            <div className="pm-cards-grid">
              {items.map((item) => (
                <article key={`${item.entity_type}-${item.id}`} className="pm-card pm-worker-card">
                  <div className="pm-worker-head">
                    <div>
                      <div className="pm-badge-row">
                        <span className={`pm-badge ${item.entity_type === "team" ? "pm-badge-amber" : "pm-badge-sky"}`}>
                          {item.entity_type === "team"
                            ? lang === "te"
                              ? `బృందం (${item.total_slots})`
                              : `Team (${item.total_slots})`
                            : lang === "te"
                            ? "స్వతంత్ర కూలీ"
                            : "Independent"}
                        </span>
                        {item.is_verified && (
                          <span className="pm-badge pm-badge-green">
                            <ShieldCheck size={13} aria-hidden="true" /> {t(lang, "verified")}
                          </span>
                        )}
                        {item.is_new_talent && (
                          <span className="pm-badge pm-badge-purple">{t(lang, "newTalent")}</span>
                        )}
                      </div>
                      <h3 className="pm-worker-name">{item.name}</h3>
                      {item.leader_name && (
                        <p className="pm-muted">
                          {lang === "te" ? "లీడర్:" : "Leader:"} {item.leader_name} · {item.phone_masked}
                        </p>
                      )}
                    </div>
                    <div className="pm-rating-box">
                      <Star size={16} fill="#D97706" color="#D97706" aria-hidden="true" />
                      <strong>{item.total_reviews > 0 ? item.avg_rating.toFixed(1) : "New"}</strong>
                      <span>({item.total_reviews})</span>
                    </div>
                  </div>

                  <p className="pm-desc">{item.description}</p>

                  <div className="pm-meta-grid">
                    <span>
                      <MapPin size={15} aria-hidden="true" /> {item.village}
                      {item.distance_km != null ? ` · ${item.distance_km} km` : ""}
                    </span>
                    <span>
                      <Users size={15} aria-hidden="true" />{" "}
                      {t(lang, "availableSlots", { n: item.available_slots_on_date })}
                    </span>
                    <span>
                      <Truck size={15} aria-hidden="true" />{" "}
                      {item.has_transport ? t(lang, "transportYes") : t(lang, "transportNo")}
                    </span>
                  </div>

                  <div className="pm-skill-tags">
                    {item.skills.map((s) => (
                      <span key={s.id} className="pm-skill-tag">
                        <SkillIcon icon={s.icon} size={13} />
                        {lang === "te" ? s.name_te : s.name_en}
                      </span>
                    ))}
                  </div>

                  <div className="pm-worker-footer">
                    <div>
                      <span className="pm-price">₹{item.daily_wage_per_worker}</span>
                      <span className="pm-muted"> {t(lang, "perDay")}</span>
                    </div>
                    <div className="pm-btn-row">
                      <button
                        type="button"
                        className="pm-btn pm-btn-secondary pm-btn-sm"
                        onClick={() => openDetails(item)}
                      >
                        {lang === "te" ? "రివ్యూలు" : "Reviews"}
                      </button>
                      <button
                        type="button"
                        className="pm-btn pm-btn-primary pm-btn-sm"
                        onClick={() => openBookDialog(item)}
                      >
                        {t(lang, "bookNow")}
                      </button>
                    </div>
                  </div>
                </article>
              ))}
              {!loading && items.length === 0 && (
                <div className="pm-card pm-empty-state">
                  <p>
                    {lang === "te"
                      ? "ఈ ఫిల్టర్లకు కూలీలు అందుబాటులో లేరు. దూరం పెంచండి లేదా తక్షణ అవసరం పోస్ట్ చేయండి."
                      : "No workers match your current filters. Try increasing distance or posting an Urgent Work alert."}
                  </p>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* TAB 2: URGENT WORK (SECTION 5B) */}
      {activeTab === "urgent" && (
        <div className="pm-grid-2">
          <section className="pm-card">
            <h2 className="pm-card-title">
              <AlertTriangle size={20} color="#DC2626" aria-hidden="true" />{" "}
              {lang === "te" ? "తక్షణ పని అవసరం పోస్ట్ చేయండి" : "Post Urgent Work Requirement"}
            </h2>
            <p className="pm-muted">
              {lang === "te"
                ? "దగ్గరలోని అందుబాటులో ఉన్న కూలీలు & బృందాలకు వెంటనే నోటిఫికేషన్ వెళ్తుంది."
                : "Immediately notifies all matching available workers and team leaders within your chosen radius."}
            </p>
            <form onSubmit={handleCreateUrgent} className="pm-form">
              <div className="pm-field">
                <label htmlFor="urg-skill">{lang === "te" ? "పని రకం" : "Skill Needed"}</label>
                <select
                  id="urg-skill"
                  value={urgentSkillId}
                  onChange={(e) => setUrgentSkillId(Number(e.target.value))}
                >
                  {skills.map((s) => (
                    <option key={s.id} value={s.id}>
                      {lang === "te" ? `${s.name_te} (${s.name_en})` : s.name_en}
                    </option>
                  ))}
                </select>
              </div>
              <div className="pm-grid-2">
                <div className="pm-field">
                  <label htmlFor="urg-workers">{t(lang, "workersNeeded")}</label>
                  <input
                    id="urg-workers"
                    type="number"
                    min={1}
                    max={100}
                    required
                    value={urgentWorkers}
                    onChange={(e) => setUrgentWorkers(Number(e.target.value))}
                  />
                </div>
                <div className="pm-field">
                  <label htmlFor="urg-wage">{lang === "te" ? "రోజువారీ కూలీ (₹)" : "Wage / Worker (₹)"}</label>
                  <input
                    id="urg-wage"
                    type="number"
                    min={100}
                    max={5000}
                    required
                    value={urgentWage}
                    onChange={(e) => setUrgentWage(Number(e.target.value))}
                  />
                </div>
              </div>
              <div className="pm-grid-3">
                <div className="pm-field">
                  <label htmlFor="urg-date">{t(lang, "workDate")}</label>
                  <input
                    id="urg-date"
                    type="date"
                    required
                    value={urgentDate}
                    onChange={(e) => setUrgentDate(e.target.value)}
                  />
                </div>
                <div className="pm-field">
                  <label htmlFor="urg-time">{lang === "te" ? "సమయం" : "Start Time"}</label>
                  <input
                    id="urg-time"
                    type="text"
                    required
                    value={urgentTime}
                    onChange={(e) => setUrgentTime(e.target.value)}
                  />
                </div>
                <div className="pm-field">
                  <label htmlFor="urg-rad">{t(lang, "radiusLabel")}</label>
                  <select
                    id="urg-rad"
                    value={urgentRadius}
                    onChange={(e) => setUrgentRadius(Number(e.target.value))}
                  >
                    {[5, 10, 20, 30].map((km) => (
                      <option key={km} value={km}>
                        {km} km
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="pm-field">
                <label htmlFor="urg-notes">{t(lang, "notesLabel")}</label>
                <textarea
                  id="urg-notes"
                  rows={2}
                  placeholder={lang === "te" ? "ఉదా: వర్షం కారణంగా తక్షణ వరి కోత" : "e.g., Urgent harvesting before rain"}
                  value={urgentNotes}
                  onChange={(e) => setUrgentNotes(e.target.value)}
                />
              </div>
              <button type="submit" className="pm-btn pm-btn-urgent pm-btn-block">
                <AlertTriangle size={18} aria-hidden="true" />
                <span>{lang === "te" ? "తక్షణ అలర్ట్ పంపండి" : "Broadcast Urgent Work Alert"}</span>
              </button>
            </form>
          </section>

          <section className="pm-card">
            <h2 className="pm-card-title">{lang === "te" ? "ప్రస్తుత తక్షణ అభ్యర్థనలు" : "Active Urgent Requests"}</h2>
            <div className="pm-stack-sm">
              {urgentList.map((u) => (
                <div key={u.id} className="pm-urgent-item">
                  <div className="pm-badge-row">
                    <span className="pm-badge pm-badge-red">URGENT</span>
                    <span className="pm-badge pm-badge-amber">Within {u.radius_km} km</span>
                  </div>
                  <strong>
                    Need {u.workers_required} workers · {u.skill ? (lang === "te" ? u.skill.name_te : u.skill.name_en) : ""}
                  </strong>
                  <p className="pm-muted">
                    {u.work_date} at {u.work_time} · {u.village} · ₹{u.wage_per_worker}/worker
                  </p>
                  {u.notes && <p>{u.notes}</p>}
                </div>
              ))}
              {urgentList.length === 0 && <p className="pm-muted">No open urgent alerts right now.</p>}
            </div>
          </section>
        </div>
      )}

      {/* TAB 3: MY BOOKINGS & PAYMENTS */}
      {activeTab === "bookings" && (
        <div className="pm-stack-sm">
          {bookings.map((b) => {
            const hasAdvance = b.payments.some((p) => p.payment_type === "advance" && p.status === "confirmed");
            const totalPaid = b.payments
              .filter((p) => p.payment_type !== "refund" && p.status === "confirmed")
              .reduce((acc, p) => acc + p.amount, 0);
            const remainingDue = Math.max(0, b.total_estimated_wage - totalPaid);

            return (
              <article key={b.id} className="pm-card pm-booking-card">
                <div className="pm-booking-head">
                  <div>
                    <div className="pm-badge-row">
                      <span className={`pm-status pm-status-${b.status}`}>{b.status.replace("_", " ").toUpperCase()}</span>
                      {b.is_urgent && <span className="pm-badge pm-badge-red">URGENT</span>}
                    </div>
                    <h3>
                      {b.target_name} · {b.workers_required} {lang === "te" ? "మంది కూలీలు" : "worker(s)"}
                    </h3>
                    <p className="pm-muted">
                      {b.work_date} ({b.work_time}) · {b.skill ? (lang === "te" ? b.skill.name_te : b.skill.name_en) : ""}
                    </p>
                  </div>
                  <div className="pm-wage-box">
                    <strong>₹{b.total_estimated_wage}</strong>
                    <small>
                      {lang === "te" ? "అడ్వాన్స్:" : "Adv:"} ₹{b.advance_amount} ·{" "}
                      {lang === "te" ? "బాకీ:" : "Due:"} ₹{remainingDue}
                    </small>
                  </div>
                </div>

                <div className="pm-booking-meta">
                  <span>
                    <MapPin size={15} aria-hidden="true" /> {b.village} ·{" "}
                    {b.exact_location_shared ? b.exact_address : t(lang, "exactAddressHint")}
                  </span>
                  <span>{b.target_phone}</span>
                </div>

                {b.payments.length > 0 && (
                  <div className="pm-payment-strip">
                    {b.payments.map((p) => (
                      <span key={p.id} className="pm-badge pm-badge-green">
                        <CheckCircle2 size={13} aria-hidden="true" /> {p.payment_type}: ₹{p.amount} ({p.upi_ref})
                      </span>
                    ))}
                  </div>
                )}

                {b.review && (
                  <div className="pm-review-inline">
                    <Star size={15} fill="#D97706" color="#D97706" aria-hidden="true" />
                    <strong>{b.review.overall}★ Verified Review:</strong> “{b.review.comment}”
                  </div>
                )}

                <div className="pm-btn-row">
                  {b.status === "accepted" && !hasAdvance && (
                    <button
                      type="button"
                      className="pm-btn pm-btn-primary pm-btn-sm"
                      onClick={() => setPaymentModal({ booking: b, type: "advance" })}
                    >
                      <CreditCard size={16} aria-hidden="true" />
                      <span>{t(lang, "payAdvanceBtn")} (₹{b.advance_amount})</span>
                    </button>
                  )}
                  {(b.status === "completed" || b.status === "advance_paid") && remainingDue > 0 && (
                    <button
                      type="button"
                      className="pm-btn pm-btn-primary pm-btn-sm"
                      onClick={() => setPaymentModal({ booking: b, type: "final" })}
                    >
                      <CreditCard size={16} aria-hidden="true" />
                      <span>{t(lang, "payFinalBtn")} (₹{remainingDue})</span>
                    </button>
                  )}
                  {b.status === "completed" && !b.review && (
                    <button
                      type="button"
                      className="pm-btn pm-btn-amber pm-btn-sm"
                      onClick={() => setReviewBooking(b)}
                    >
                      <Star size={16} aria-hidden="true" />
                      <span>{t(lang, "rateWorkBtn")}</span>
                    </button>
                  )}
                  {["pending", "accepted", "advance_paid"].includes(b.status) && (
                    <button
                      type="button"
                      className="pm-btn pm-btn-secondary pm-btn-sm"
                      onClick={() => handleCancelBooking(b)}
                    >
                      {t(lang, "cancelBookingBtn")}
                    </button>
                  )}
                </div>
              </article>
            );
          })}
        </div>
      )}

      {/* BOOKING MODAL */}
      <ModalDialog
        open={bookingTarget !== null}
        title={t(lang, "confirmBookingTitle")}
        onClose={() => setBookingTarget(null)}
      >
        {bookingTarget && (
          <form onSubmit={handleCreateBooking} className="pm-form">
            <div className="pm-summary-box">
              <strong>{bookingTarget.name}</strong>
              <p className="pm-muted">
                {workDate} · ₹{bookingTarget.daily_wage_per_worker} {t(lang, "perDay")}
              </p>
            </div>

            {bookingTarget.entity_type === "team" && (
              <div className="pm-field">
                <label htmlFor="bk-count">
                  {t(lang, "workersNeeded")} (max {bookingTarget.available_slots_on_date})
                </label>
                <input
                  id="bk-count"
                  type="number"
                  min={1}
                  max={bookingTarget.available_slots_on_date}
                  required
                  value={bookingWorkers}
                  onChange={(e) => setBookingWorkers(Math.max(1, Number(e.target.value)))}
                />
              </div>
            )}

            <div className="pm-wage-breakdown">
              <h4>{t(lang, "wageSummary")}</h4>
              <div>
                <span>{t(lang, "totalWage")}:</span>
                <strong>₹{bookingWorkers * bookingTarget.daily_wage_per_worker}</strong>
              </div>
              <div>
                <span>{t(lang, "advance20")}:</span>
                <strong>₹{Math.round(bookingWorkers * bookingTarget.daily_wage_per_worker * 0.2)}</strong>
              </div>
              <div>
                <span>{t(lang, "remaining80")}:</span>
                <strong>
                  ₹
                  {bookingWorkers * bookingTarget.daily_wage_per_worker -
                    Math.round(bookingWorkers * bookingTarget.daily_wage_per_worker * 0.2)}
                </strong>
              </div>
            </div>

            <div className="pm-field">
              <label htmlFor="bk-addr">{t(lang, "exactAddressLabel")}</label>
              <p className="pm-field-hint">{t(lang, "exactAddressHint")}</p>
              <input
                id="bk-addr"
                type="text"
                required
                value={exactAddress}
                onChange={(e) => setExactAddress(e.target.value)}
              />
            </div>

            <div className="pm-field">
              <label htmlFor="bk-notes">{t(lang, "notesLabel")}</label>
              <textarea
                id="bk-notes"
                rows={2}
                value={bookingNotes}
                onChange={(e) => setBookingNotes(e.target.value)}
              />
            </div>

            <div className="pm-btn-row">
              <button type="button" className="pm-btn pm-btn-secondary" onClick={() => setBookingTarget(null)}>
                {t(lang, "cancel")}
              </button>
              <button type="submit" className="pm-btn pm-btn-primary">
                {t(lang, "sendBookingBtn")}
              </button>
            </div>
          </form>
        )}
      </ModalDialog>

      {/* VERIFIED REVIEWS MODAL */}
      <ModalDialog
        open={detailData !== null}
        title={detailData?.team_name || detailData?.name || "Profile"}
        onClose={() => setDetailData(null)}
      >
        {detailData && (
          <div className="pm-stack-sm">
            <p>{detailData.description || detailData.bio}</p>
            <p className="pm-muted">
              {detailData.village}, {detailData.mandal} · {detailData.experience_years} yrs exp ·{" "}
              {detailData.languages_spoken}
            </p>
            {detailData.members?.length > 0 && (
              <div>
                <h4>{lang === "te" ? "బృంద సభ్యులు" : "Team Roster"}</h4>
                <div className="pm-chip-row">
                  {detailData.members.map((m: any) => (
                    <span key={m.id} className="pm-skill-tag">
                      {m.member_name} ({m.primary_skill})
                    </span>
                  ))}
                </div>
              </div>
            )}
            <h4>{lang === "te" ? "ధృవీకరించబడిన రైతు రివ్యూలు" : "Verified Farmer Reviews"}</h4>
            {detailData.reviews?.length > 0 ? (
              detailData.reviews.map((r: any) => (
                <div key={r.id} className="pm-review-box">
                  <div className="pm-toolbar-between">
                    <strong>{r.reviewer_name}</strong>
                    <span>★ {r.overall}</span>
                  </div>
                  <p>“{r.comment}”</p>
                  <small className="pm-muted">
                    Punctuality {r.punctuality}/5 · Quality {r.quality}/5 · Behaviour {r.behaviour}/5 · Coordination{" "}
                    {r.coordination}/5
                  </small>
                </div>
              ))
            ) : (
              <p className="pm-muted">No verified reviews yet — eligible for Fair Opportunity Boost.</p>
            )}
          </div>
        )}
      </ModalDialog>

      {/* UPI PAYMENT MODAL */}
      <ModalDialog
        open={paymentModal !== null}
        title={
          paymentModal?.type === "advance"
            ? t(lang, "payAdvanceBtn")
            : t(lang, "payFinalBtn")
        }
        onClose={() => setPaymentModal(null)}
      >
        {paymentModal && (
          <form onSubmit={handlePayment} className="pm-form">
            <div className="pm-summary-box">
              <p>
                {lang === "te"
                  ? "మొత్తం చెల్లింపు (UPI డైరెక్ట్ వెరిఫైడ్ ఫ్లో):"
                  : "Verified UPI Direct Settlement:"}
              </p>
              <strong className="pm-price">
                ₹
                {paymentModal.type === "advance"
                  ? paymentModal.booking.advance_amount
                  : paymentModal.booking.total_estimated_wage -
                    paymentModal.booking.payments
                      .filter((p) => p.payment_type !== "refund")
                      .reduce((s, p) => s + p.amount, 0)}
              </strong>
              <p className="pm-muted">
                Payee: {paymentModal.booking.target_name} ({paymentModal.booking.target_phone})
              </p>
            </div>
            <div className="pm-field">
              <label htmlFor="upi-ref">UPI Transaction Ref (optional for pilot demo)</label>
              <input
                id="upi-ref"
                type="text"
                placeholder="e.g. UPI-9948120045"
                value={upiRef}
                onChange={(e) => setUpiRef(e.target.value)}
              />
            </div>
            <div className="pm-btn-row">
              <button type="button" className="pm-btn pm-btn-secondary" onClick={() => setPaymentModal(null)}>
                {t(lang, "cancel")}
              </button>
              <button type="submit" className="pm-btn pm-btn-primary">
                Confirm UPI Payment
              </button>
            </div>
          </form>
        )}
      </ModalDialog>

      {/* VERIFIED REVIEW MODAL */}
      <ModalDialog
        open={reviewBooking !== null}
        title={t(lang, "rateWorkBtn")}
        onClose={() => setReviewBooking(null)}
      >
        {reviewBooking && (
          <form onSubmit={handleSubmitReview} className="pm-form">
            <p className="pm-muted">
              Verified booking #{reviewBooking.id} with <strong>{reviewBooking.target_name}</strong>
            </p>
            {(["punctuality", "quality", "behaviour", "coordination"] as const).map((dim) => (
              <div key={dim} className="pm-rating-input-row">
                <label htmlFor={`rate-${dim}`}>{dim.charAt(0).toUpperCase() + dim.slice(1)}</label>
                <select
                  id={`rate-${dim}`}
                  value={ratings[dim]}
                  onChange={(e) => setRatings({ ...ratings, [dim]: Number(e.target.value) })}
                >
                  {[5, 4, 3, 2, 1].map((n) => (
                    <option key={n} value={n}>
                      {n} ★
                    </option>
                  ))}
                </select>
              </div>
            ))}
            <div className="pm-field">
              <label htmlFor="rev-comment">Review Comment</label>
              <textarea
                id="rev-comment"
                rows={3}
                required
                placeholder="Completed the harvesting work on time. Very cooperative team."
                value={reviewComment}
                onChange={(e) => setReviewComment(e.target.value)}
              />
            </div>
            <div className="pm-btn-row">
              <button type="button" className="pm-btn pm-btn-secondary" onClick={() => setReviewBooking(null)}>
                {t(lang, "cancel")}
              </button>
              <button type="submit" className="pm-btn pm-btn-primary">
                Submit Verified Review
              </button>
            </div>
          </form>
        )}
      </ModalDialog>
    </div>
  );
}
