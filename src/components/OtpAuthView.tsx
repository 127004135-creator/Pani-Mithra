import React, { useEffect, useRef, useState } from "react";
import { ShieldCheck, Smartphone, Sparkles, Tractor, UserCheck, Users } from "lucide-react";
import { api } from "../api";
import { t } from "../i18n";
import type { Lang, Role, User } from "../types";

interface OtpAuthViewProps {
  lang: Lang;
  demoUsers: User[];
  onAuthenticated: (user: User) => void;
}

export function OtpAuthView({ lang, demoUsers, onAuthenticated }: OtpAuthViewProps) {
  const [step, setStep] = useState<"phone" | "otp">("phone");
  const [phone, setPhone] = useState("");
  const [otp, setOtp] = useState("");
  const [demoOtpHint, setDemoOtpHint] = useState("");
  const [existingUser, setExistingUser] = useState(false);

  const [name, setName] = useState("");
  const [role, setRole] = useState<Role>("farmer");
  const [village, setVillage] = useState("Vuyyuru");
  const [mandal, setMandal] = useState("Vuyyuru");
  const [district, setDistrict] = useState("Krishna");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const otpFormRef = useRef<HTMLFormElement>(null);
  const otpInputRef = useRef<HTMLInputElement>(null);
  const abortRef = useRef<AbortController | null>(null);

  const stopWebOtp = () => {
    if (abortRef.current) {
      abortRef.current.abort();
      abortRef.current = null;
    }
  };

  // WebOTP API lifecycle tied to OTP step
  useEffect(() => {
    if (step !== "otp") {
      stopWebOtp();
      return;
    }
    if (!("OTPCredential" in window)) return;

    stopWebOtp();
    const ac = new AbortController();
    abortRef.current = ac;

    (navigator.credentials as any)
      .get({ otp: { transport: ["sms"] }, signal: ac.signal })
      .then((cred: any) => {
        if (cred?.code && otpInputRef.current) {
          setOtp(cred.code);
          otpFormRef.current?.requestSubmit();
        }
      })
      .catch((err: any) => {
        if (err?.name !== "AbortError") {
          console.debug("WebOTP not received:", err?.message);
        }
      });

    return () => stopWebOtp();
  }, [step]);

  const handleRequestOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await api.requestOtp(phone.trim());
      setDemoOtpHint(res.demo_otp);
      setExistingUser(res.existing_user);
      setStep("otp");
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    stopWebOtp();
    setError("");
    setLoading(true);
    try {
      const user = await api.verifyOtp({
        phone: phone.trim(),
        code: otp.trim(),
        name: existingUser ? undefined : name.trim(),
        role,
        language: lang,
        village: village.trim(),
        mandal: mandal.trim(),
        district: district.trim(),
      });
      onAuthenticated(user);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const roleBadge = (r: Role) => {
    if (r === "farmer") return <Tractor size={18} aria-hidden="true" />;
    if (r === "team_leader") return <Users size={18} aria-hidden="true" />;
    if (r === "worker") return <UserCheck size={18} aria-hidden="true" />;
    return <ShieldCheck size={18} aria-hidden="true" />;
  };

  return (
    <div className="pm-auth-layout">
      <section className="pm-card pm-auth-hero">
        <div className="pm-hero-badge">
          <Sparkles size={16} aria-hidden="true" />
          <span>{lang === "te" ? "గ్రామీణ ఉపాధి వేదిక · ఆంధ్రప్రదేశ్ పైలట్" : "Rural Employment Pilot · 3 Villages"}</span>
        </div>
        <h2 className="pm-hero-title">{t(lang, "tagline")}</h2>
        <p className="pm-hero-sub">{t(lang, "taglineSub")}</p>

        <div className="pm-demo-box">
          <h3 className="pm-section-heading">{t(lang, "demoQuickLogin")}</h3>
          <div className="pm-demo-grid">
            {demoUsers.slice(0, 6).map((u) => (
              <button
                key={u.id}
                type="button"
                className="pm-demo-pill"
                onClick={() => onAuthenticated(u)}
              >
                <span className="pm-demo-icon">{roleBadge(u.role)}</span>
                <span className="pm-demo-text">
                  <strong>{u.name}</strong>
                  <small>
                    {u.role.replace("_", " ")} · {u.village}
                  </small>
                </span>
              </button>
            ))}
          </div>
        </div>
      </section>

      <section className="pm-card pm-auth-form-card">
        <div className="pm-card-head">
          <Smartphone size={22} className="pm-green-icon" aria-hidden="true" />
          <div>
            <h2>{t(lang, "loginTitle")}</h2>
            <p className="pm-muted">{t(lang, "loginSubtitle")}</p>
          </div>
        </div>

        {error && (
          <div className="pm-alert pm-alert-error" role="alert">
            {error}
          </div>
        )}

        {step === "phone" ? (
          <form onSubmit={handleRequestOtp} className="pm-form">
            <div className="pm-field">
              <label htmlFor="auth-phone">
                {t(lang, "phoneLabel")} <span aria-hidden="true">*</span>
              </label>
              <input
                id="auth-phone"
                name="phone"
                type="tel"
                inputMode="numeric"
                autoComplete="tel-national"
                pattern="\d{10,15}"
                maxLength={15}
                required
                placeholder="9848011111"
                value={phone}
                onChange={(e) => setPhone(e.target.value.replace(/\D/g, ""))}
              />
            </div>
            <button type="submit" className="pm-btn pm-btn-primary pm-btn-block" disabled={loading}>
              {loading ? "…" : t(lang, "sendOtp")}
            </button>
          </form>
        ) : (
          <form ref={otpFormRef} onSubmit={handleVerifyOtp} className="pm-form" method="POST">
            {demoOtpHint && (
              <div className="pm-alert pm-alert-info" role="status">
                <strong>Pilot SMS Preview:</strong> Code <code>{demoOtpHint}</code> (or <code>123456</code>)
              </div>
            )}

            <div className="pm-field">
              <label htmlFor="otp-input">
                {t(lang, "otpLabel")} <span aria-hidden="true">*</span>
              </label>
              <p id="otp-format-hint" className="pm-field-hint">
                {t(lang, "otpHint")}
              </p>
              <input
                ref={otpInputRef}
                id="otp-input"
                name="otp"
                type="text"
                inputMode="numeric"
                autoComplete="one-time-code"
                pattern="\d{6}"
                maxLength={6}
                required
                aria-describedby="otp-format-hint"
                className="pm-otp-input"
                value={otp}
                onChange={(e) => setOtp(e.target.value.replace(/\D/g, ""))}
              />
            </div>

            {!existingUser && (
              <>
                <div className="pm-field">
                  <label htmlFor="reg-name">
                    {t(lang, "nameLabel")} <span aria-hidden="true">*</span>
                  </label>
                  <input
                    id="reg-name"
                    name="name"
                    type="text"
                    autoComplete="name"
                    required
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                  />
                </div>

                <fieldset className="pm-fieldset">
                  <legend>{t(lang, "roleLabel")}</legend>
                  {(
                    [
                      ["farmer", t(lang, "roleFarmer")],
                      ["team_leader", t(lang, "roleLeader")],
                      ["worker", t(lang, "roleWorker")],
                    ] as Array<[Role, string]>
                  ).map(([val, label]) => (
                    <label key={val} className="pm-radio-row">
                      <input
                        type="radio"
                        name="role"
                        value={val}
                        checked={role === val}
                        onChange={() => setRole(val)}
                      />
                      <span>{label}</span>
                    </label>
                  ))}
                </fieldset>

                <div className="pm-grid-3">
                  <div className="pm-field">
                    <label htmlFor="reg-village">{t(lang, "villageLabel")}</label>
                    <input
                      id="reg-village"
                      name="village"
                      type="text"
                      value={village}
                      onChange={(e) => setVillage(e.target.value)}
                    />
                  </div>
                  <div className="pm-field">
                    <label htmlFor="reg-mandal">{t(lang, "mandalLabel")}</label>
                    <input
                      id="reg-mandal"
                      name="mandal"
                      type="text"
                      value={mandal}
                      onChange={(e) => setMandal(e.target.value)}
                    />
                  </div>
                  <div className="pm-field">
                    <label htmlFor="reg-district">{t(lang, "districtLabel")}</label>
                    <input
                      id="reg-district"
                      name="district"
                      type="text"
                      value={district}
                      onChange={(e) => setDistrict(e.target.value)}
                    />
                  </div>
                </div>
              </>
            )}

            <div className="pm-btn-row">
              <button
                type="button"
                className="pm-btn pm-btn-secondary"
                onClick={() => {
                  stopWebOtp();
                  setStep("phone");
                }}
              >
                {t(lang, "cancel")}
              </button>
              <button type="submit" className="pm-btn pm-btn-primary" disabled={loading}>
                {t(lang, "verifyOtp")}
              </button>
            </div>
          </form>
        )}
      </section>
    </div>
  );
}
