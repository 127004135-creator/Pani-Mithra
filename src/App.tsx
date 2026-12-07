import { useCallback, useEffect, useState } from "react";
import { Bell, Globe, LogOut, ShieldCheck, Sprout, WifiOff } from "lucide-react";
import { api, cacheLoad, cacheSave } from "./api";
import { AdminDashboard } from "./components/AdminDashboard";
import { FarmerWorkspace } from "./components/FarmerWorkspace";
import { ModalDialog } from "./components/ModalDialog";
import { OtpAuthView } from "./components/OtpAuthView";
import { WorkerTeamWorkspace } from "./components/WorkerTeamWorkspace";
import { t } from "./i18n";
import type { Lang, NotificationItem, Skill, User } from "./types";

export function App() {
  const [lang, setLang] = useState<Lang>(() => {
    const saved = localStorage.getItem("panimitra:lang");
    return saved === "en" ? "en" : "te";
  });
  const [user, setUser] = useState<User | null>(() => cacheLoad<User>("current_user"));
  const [skills, setSkills] = useState<Skill[]>(() => cacheLoad<Skill[]>("skills") ?? []);
  const [demoUsers, setDemoUsers] = useState<User[]>([]);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [notifOpen, setNotifOpen] = useState(false);
  const [isOffline, setIsOffline] = useState(!navigator.onLine);

  useEffect(() => {
    document.documentElement.lang = lang;
    localStorage.setItem("panimitra:lang", lang);
  }, [lang]);

  useEffect(() => {
    const onOnline = () => setIsOffline(false);
    const onOffline = () => setIsOffline(true);
    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);
    return () => {
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
    };
  }, []);

  useEffect(() => {
    api
      .getSkills()
      .then((s) => {
        setSkills(s);
        cacheSave("skills", s);
      })
      .catch(() => {});
    api
      .listDemoUsers()
      .then(setDemoUsers)
      .catch(() => {});
  }, []);

  const refreshNotifications = useCallback(async () => {
    if (!user) return;
    try {
      const list = await api.getNotifications(user.id);
      setNotifications(list);
    } catch {
      // ignore offline
    }
  }, [user]);

  useEffect(() => {
    refreshNotifications();
  }, [refreshNotifications]);

  const handleAuth = (u: User) => {
    setUser(u);
    cacheSave("current_user", u);
    if (u.language === "en" || u.language === "te") {
      setLang(u.language);
    }
  };

  const handleSignOut = () => {
    setUser(null);
    localStorage.removeItem("panimitra:current_user");
    setNotifications([]);
  };

  const handleMarkAllRead = async () => {
    if (!user) return;
    await api.markAllNotificationsRead(user.id);
    await refreshNotifications();
  };

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  return (
    <div className="pm-app">
      <header className="pm-header">
        <div className="pm-header-inner">
          <div className="pm-brand">
            <div className="pm-logo-mark" aria-hidden="true">
              <Sprout size={24} />
            </div>
            <div>
              <div className="pm-brand-title">
                <strong>{t(lang, "brandName")}</strong>
                <span className="pm-brand-sub">{t(lang, "brandNative")}</span>
              </div>
              <p className="pm-brand-tagline">{t(lang, "tagline")}</p>
            </div>
          </div>

          <div className="pm-header-actions">
            <button
              type="button"
              className="pm-btn pm-btn-ghost pm-btn-sm"
              onClick={() => setLang(lang === "te" ? "en" : "te")}
              aria-label="Toggle Telugu or English language"
            >
              <Globe size={18} aria-hidden="true" />
              <span>{t(lang, "switchLang")}</span>
            </button>

            {user && (
              <>
                <button
                  type="button"
                  className="pm-btn pm-btn-ghost pm-btn-sm pm-notif-btn"
                  onClick={() => setNotifOpen(true)}
                  aria-label={`${t(lang, "notifications")} (${unreadCount})`}
                >
                  <Bell size={18} aria-hidden="true" />
                  {unreadCount > 0 && <span className="pm-notif-dot">{unreadCount}</span>}
                </button>

                <div className="pm-user-chip">
                  <span className="pm-user-name">{user.name}</span>
                  <span className="pm-user-role">
                    {user.role.replace("_", " ")} · {user.village}
                    {user.is_verified && <ShieldCheck size={13} aria-hidden="true" />}
                  </span>
                </div>

                <button
                  type="button"
                  className="pm-btn pm-btn-ghost pm-btn-sm"
                  onClick={handleSignOut}
                >
                  <LogOut size={16} aria-hidden="true" />
                  <span>{t(lang, "signOut")}</span>
                </button>
              </>
            )}
          </div>
        </div>
      </header>

      {isOffline && (
        <div className="pm-offline-bar" role="status">
          <WifiOff size={16} aria-hidden="true" />
          <span>{t(lang, "offlineNotice")}</span>
        </div>
      )}

      <main className="pm-main">
        {!user ? (
          <OtpAuthView lang={lang} demoUsers={demoUsers} onAuthenticated={handleAuth} />
        ) : user.role === "farmer" ? (
          <FarmerWorkspace
            user={user}
            lang={lang}
            skills={skills}
            onRefreshNotifications={refreshNotifications}
          />
        ) : user.role === "admin" ? (
          <AdminDashboard lang={lang} />
        ) : (
          <WorkerTeamWorkspace
            user={user}
            lang={lang}
            skills={skills}
            onRefreshNotifications={refreshNotifications}
          />
        )}
      </main>

      <ModalDialog
        open={notifOpen}
        title={t(lang, "notifications")}
        onClose={() => setNotifOpen(false)}
      >
        <div className="pm-stack-sm">
          {notifications.length > 0 && (
            <button type="button" className="pm-btn pm-btn-secondary pm-btn-sm" onClick={handleMarkAllRead}>
              {t(lang, "markAllRead")}
            </button>
          )}
          {notifications.map((n) => (
            <div key={n.id} className={`pm-notif-item ${n.is_read ? "" : "is-unread"}`}>
              <strong>{lang === "te" ? n.title_te : n.title_en}</strong>
              <p>{lang === "te" ? n.message_te : n.message_en}</p>
            </div>
          ))}
          {notifications.length === 0 && <p className="pm-muted">{t(lang, "noNotifications")}</p>}
        </div>
      </ModalDialog>
    </div>
  );
}

export default App;
