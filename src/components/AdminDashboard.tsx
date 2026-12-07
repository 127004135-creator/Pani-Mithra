import { useCallback, useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, IndianRupee, ShieldCheck, Users } from "lucide-react";
import { api } from "../api";
import { t } from "../i18n";
import type { Lang } from "../types";

export function AdminDashboard({ lang }: { lang: Lang }) {
  const [overview, setOverview] = useState<any | null>(null);
  const [users, setUsers] = useState<any[]>([]);
  const [bookings, setBookings] = useState<any[]>([]);
  const [complaints, setComplaints] = useState<any[]>([]);
  const [statusNote, setStatusNote] = useState("");

  const loadAdmin = useCallback(async () => {
    const [ov, us, bk, cm] = await Promise.all([
      api.getAdminOverview(),
      api.getAdminUsers(),
      api.getBookings({}),
      api.getAdminComplaints(),
    ]);
    setOverview(ov);
    setUsers(us);
    setBookings(bk);
    setComplaints(cm);
  }, []);

  useEffect(() => {
    loadAdmin();
  }, [loadAdmin]);

  const handleVerify = async (userId: number, current: boolean) => {
    await api.verifyUser(userId, !current);
    setStatusNote(`Updated verification status for user #${userId}`);
    await loadAdmin();
  };

  const handleToggleActive = async (userId: number, current: boolean) => {
    await api.toggleUserActive(userId, !current);
    setStatusNote(`Updated active status for user #${userId}`);
    await loadAdmin();
  };

  const handleComplaintResolve = async (id: number, status: string) => {
    await api.updateComplaint(id, status, `Reviewed by coordinator (${status})`);
    setStatusNote(`Complaint #${id} marked as ${status}`);
    await loadAdmin();
  };

  if (!overview) return <div className="pm-card">Loading admin analytics…</div>;

  const k = overview.kpis;

  return (
    <div className="pm-stack">
      <section className="pm-card">
        <h2 className="pm-card-title">{t(lang, "adminTitle")}</h2>
        <p className="pm-muted">{t(lang, "adminSubtitle")}</p>
        {statusNote && (
          <div className="pm-alert pm-alert-ok" role="status">
            {statusNote}
          </div>
        )}

        <div className="pm-kpi-grid">
          <div className="pm-kpi-card">
            <Users size={20} aria-hidden="true" />
            <strong>{k.employment_opportunities_created}</strong>
            <span>Employment Slots Created</span>
          </div>
          <div className="pm-kpi-card">
            <IndianRupee size={20} aria-hidden="true" />
            <strong>₹{k.total_wages_facilitated}</strong>
            <span>Wages Facilitated</span>
          </div>
          <div className="pm-kpi-card">
            <CheckCircle2 size={20} aria-hidden="true" />
            <strong>
              {k.completed_bookings} / {k.total_bookings}
            </strong>
            <span>Completed / Total Bookings</span>
          </div>
          <div className="pm-kpi-card">
            <ShieldCheck size={20} aria-hidden="true" />
            <strong>
              {k.farmers}F · {k.teams}T · {k.independent_workers}W
            </strong>
            <span>Registered Roles</span>
          </div>
          <div className="pm-kpi-card">
            <AlertCircle size={20} aria-hidden="true" />
            <strong>{k.open_complaints}</strong>
            <span>Open Complaints</span>
          </div>
        </div>
      </section>

      {/* Village-wise statistics */}
      <section className="pm-card">
        <h3 className="pm-section-heading">Village-Wise Pilot Statistics</h3>
        <div tabIndex={0} role="region" aria-label="Village-wise statistics" className="pm-table-wrapper">
          <table className="pm-table">
            <thead>
              <tr>
                <th>Village</th>
                <th>Farmers</th>
                <th>Team Leaders</th>
                <th>Independent Workers</th>
                <th>Total Bookings</th>
                <th>Jobs Created</th>
              </tr>
            </thead>
            <tbody>
              {overview.village_stats.map((v: any) => (
                <tr key={v.village}>
                  <th>{v.village}</th>
                  <td data-label="Farmers">{v.farmers}</td>
                  <td data-label="Team Leaders">{v.team_leaders}</td>
                  <td data-label="Workers">{v.workers}</td>
                  <td data-label="Bookings">{v.bookings}</td>
                  <td data-label="Jobs">{v.jobs_created}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* User Verification & Moderation */}
      <section className="pm-card">
        <h3 className="pm-section-heading">Verify Farmers, Team Leaders & Independent Workers</h3>
        <div tabIndex={0} role="region" aria-label="User verification table" className="pm-table-wrapper">
          <table className="pm-table">
            <thead>
              <tr>
                <th>Name</th>
                <th>Role</th>
                <th>Phone</th>
                <th>Village</th>
                <th>Verification</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id}>
                  <th>{u.name}</th>
                  <td data-label="Role">{u.role}</td>
                  <td data-label="Phone">{u.phone}</td>
                  <td data-label="Village">{u.village}</td>
                  <td data-label="Status">
                    <span className={`pm-badge ${u.is_verified ? "pm-badge-green" : "pm-badge-amber"}`}>
                      {u.is_verified ? "Verified" : "Pending"}
                    </span>
                  </td>
                  <td data-label="Actions">
                    <div className="pm-btn-row">
                      <button
                        type="button"
                        className="pm-btn pm-btn-sm pm-btn-secondary"
                        onClick={() => handleVerify(u.id, u.is_verified)}
                      >
                        {u.is_verified ? "Unverify" : "Verify"}
                      </button>
                      <button
                        type="button"
                        className="pm-btn pm-btn-sm pm-btn-secondary"
                        onClick={() => handleToggleActive(u.id, u.is_active)}
                      >
                        {u.is_active ? "Suspend" : "Activate"}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Bookings Monitor */}
      <section className="pm-card">
        <h3 className="pm-section-heading">Live Bookings Monitor</h3>
        <div tabIndex={0} role="region" aria-label="Bookings monitor" className="pm-table-wrapper">
          <table className="pm-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Farmer</th>
                <th>Worker / Team</th>
                <th>Date</th>
                <th>Workers</th>
                <th>Total Wage</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {bookings.map((b) => (
                <tr key={b.id}>
                  <th>#{b.id}</th>
                  <td data-label="Farmer">{b.farmer_name}</td>
                  <td data-label="Target">{b.target_name}</td>
                  <td data-label="Date">{b.work_date}</td>
                  <td data-label="Count">{b.workers_required}</td>
                  <td data-label="Wage">₹{b.total_estimated_wage}</td>
                  <td data-label="Status">
                    <span className={`pm-status pm-status-${b.status}`}>{b.status}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Complaints & Disputes */}
      <section className="pm-card">
        <h3 className="pm-section-heading">Complaints & Dispute Resolution</h3>
        <div className="pm-stack-sm">
          {complaints.map((c) => (
            <div key={c.id} className="pm-member-row pm-complaint-row">
              <div>
                <div className="pm-badge-row">
                  <span className="pm-badge pm-badge-amber">{c.category}</span>
                  <span className={`pm-status pm-status-${c.status}`}>{c.status}</span>
                </div>
                <p>
                  <strong>{c.reporter_name}</strong> ({c.reporter_role}): {c.description}
                </p>
                {c.admin_notes && <small className="pm-muted">Coordinator note: {c.admin_notes}</small>}
              </div>
              {c.status !== "resolved" && (
                <div className="pm-btn-row">
                  <button
                    type="button"
                    className="pm-btn pm-btn-sm pm-btn-primary"
                    onClick={() => handleComplaintResolve(c.id, "resolved")}
                  >
                    Mark Resolved
                  </button>
                  <button
                    type="button"
                    className="pm-btn pm-btn-sm pm-btn-secondary"
                    onClick={() => handleComplaintResolve(c.id, "dismissed")}
                  >
                    Dismiss
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
