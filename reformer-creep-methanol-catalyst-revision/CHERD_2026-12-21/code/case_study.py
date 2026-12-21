"""
Synthetic, reproducible case study for the revised manuscript:
"Predictive Monitoring of Reformer Tube Creep and Methanol Catalyst Degradation"

IMPORTANT SCIENTIFIC NOTE
This script does NOT simulate a real plant and does NOT validate the monitoring
methodology against industrial data. It generates SYNTHETIC data with known
injected degradations and checks whether the proposed monitoring algorithms
(1) recover the injected damage/activity trends under measurement noise, and
(2) produce the designed early warnings. Results are identifiability /
internal-consistency checks, clearly labelled as synthetic in the manuscript.

All equations, parameter values and units are documented below. Output:
  /home/z/my-project/download/case_study/results.json
  /home/z/my-project/download/case_study/*.png figures
"""
import json, math, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

try:
    fm.fontManager.addfont('/usr/share/fonts/truetype/chinese/NotoSansSC-Regular.ttf')
except Exception:
    pass
plt.rcParams['font.sans-serif'] = ['DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

OUT = "/home/z/my-project/download/case_study"
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(42)

# ------------------------------------------------------------------
# 1. Parameters (all synthetic but order-of-magnitude defensible)
# ------------------------------------------------------------------
# --- Reformer tube (Alloy 800HT-class) ---
OD   = 0.114          # m, tube outside diameter
t0   = 0.011          # m, nominal wall thickness
P0   = 2.5e6          # Pa, internal pressure (25 bar)
T_nom_C = 900.0       # degC nominal tube metal temperature
C_LM = 20.0           # Larson-Miller constant (dimensionless, log10 h)
# Synthetic master rupture curve: LMP(sigma) = A + B*log10(sigma_MPa)
A_LM = 33500.0        # K (calibrated so sigma=20 MPa @ 1173 K -> t_r~1e5 h)
B_LM = -3200.0        # K per decade of stress
D_fail = 0.8          # conservative failure damage threshold (API 579 practice)
R_g = 8.314           # J/mol/K

# --- Catalyst (Cu/ZnO/Al2O3) ---
Ea_sint = 150e3       # J/mol, sintering activation energy (literature-typical value)
T_rxn_C = 250.0       # degC reactor temperature
k0_sint = None        # calibrated below so that a(t=5 y)=0.50 at 250 degC
A_EOL   = 0.50        # end-of-life activity criterion

# --- Synthetic history ---
YEARS = 10.0
dt_day = 1.0
t_days = np.arange(0, YEARS*365 + dt_day, dt_day)
N_TUBES = 24          # subset of tubes instrumented/tracked

# ------------------------------------------------------------------
# 2. Synthetic tube metal temperature field
#    T_tube(i,t) = 900 + seasonal(6 K) + tube offset N(0,8 K)
#                  + coking drift 1.5 K/y + AR(1) noise (sigma 3 K)
#    Injected event: tube #7 hot band +25 K for 30 d in year 8
# ------------------------------------------------------------------
seasonal = 6.0*np.sin(2*np.pi*t_days/365.0)
tube_off = rng.normal(0.0, 8.0, N_TUBES)
drift = 1.5*t_days/365.0
T_hist = np.zeros((N_TUBES, len(t_days)))
for i in range(N_TUBES):
    noise = np.zeros(len(t_days)); noise[0] = rng.normal(0, 3)
    for k in range(1, len(t_days)):
        noise[k] = 0.95*noise[k-1] + rng.normal(0, 3)
    T_hist[i] = T_nom_C + seasonal + tube_off[i] + drift + noise
# injected hot band, tube 7, year 8 (days 2555-2585)
EVENT_TUBE, EVENT_D0, EVENT_D1, EVENT_DT = 7, 2555, 2585, 25.0
T7_base = T_hist[EVENT_TUBE].copy()  # baseline without hot band
T_hist[EVENT_TUBE, EVENT_D0:EVENT_D1] += EVENT_DT
# synthetic measured T (= estimated T_metal) = true + estimation error
T_EST_ERR = 10.0  # degC, systematic estimation error carried in baseline case
T_meas = T_hist + rng.normal(0, 4.0, T_hist.shape) + T_EST_ERR

# pressure noise
P_hist = P0*(1 + rng.normal(0, 0.01, len(t_days)))

# thickness: uniform metal loss 0.1 mm/y (measured by UT at turnarounds, yrs 5,10)
t_wall = t0 - 0.0001*np.maximum(t_days/365.0, 0)

# ------------------------------------------------------------------
# 3. Creep monitoring algorithm (what the digital twin computes)
# ------------------------------------------------------------------
def lmp_to_tr(T_K, sigma_MPa):
    """Time to rupture (h) from Larson-Miller with synthetic master curve."""
    LMP = A_LM + B_LM*np.log10(max(sigma_MPa, 1e-3))
    return 10.0**(LMP/T_K - C_LM)

def hoop(P, D, tw):
    return P*D/(2.0*tw)  # Barlow, Pa

def damage_evolution(T_C_hist, P_hist, tw_hist):
    """Robinson's rule D = sum dt / t_r per daily step."""
    D = np.zeros(len(t_days))
    for k in range(len(t_days)):
        T_K = T_C_hist[k] + 273.15
        sig = hoop(P_hist[k], OD, tw_hist[k])/1e6
        tr = lmp_to_tr(T_K, sig)
        D[k] = (D[k-1] if k else 0.0) + (dt_day*24.0)/tr
    return D

# true damage (from true T) and estimated damage (from T_meas)
D_true  = np.array([damage_evolution(T_hist[i], P_hist, t_wall) for i in range(N_TUBES)])
D_est   = np.array([damage_evolution(T_meas[i], P_hist, t_wall) for i in range(N_TUBES)])

# RUL estimate at year 5, assuming future conditions = current conditions
def rul_estimate(D_now, T_C_now, P_now, tw_now, D_thr=D_fail):
    if D_now >= D_thr: return 0.0
    T_K = T_C_now + 273.15
    sig = hoop(P_now, OD, tw_now)/1e6
    tr = lmp_to_tr(T_K, sig)
    rate = (24.0*365.0)/tr  # damage per year
    return (D_thr - D_now)/rate

k5 = np.searchsorted(t_days, 5*365)
rul_true = np.array([rul_estimate(D_true[i, k5], T_hist[i, k5], P0, t0 - 0.0001*5) for i in range(N_TUBES)])
rul_est  = np.array([rul_estimate(D_est[i, k5],  T_meas[i, k5], P0, t0 - 0.0001*5) for i in range(N_TUBES)])
mape_rul = float(np.mean(np.abs((rul_est - rul_true)/rul_true))*100)

# damage estimate MAPE at year 5 for varying systematic T estimation error
err_table = {}
for dT in [0, 1, 2, 3, 5, 10, 15]:
    D_est_dT = np.array([damage_evolution(T_hist[i] + dT, P_hist, t_wall) for i in range(N_TUBES)])
    err_table[dT] = float(np.mean(np.abs((D_est_dT[:, k5] - D_true[:, k5])/D_true[:, k5]))*100)

# sensitivity of predicted t_r to +/-10 K, +/-2 bar, +/-0.5 mm
T_K = 1173.15; sig = hoop(P0, OD, t0)/1e6
base_tr = lmp_to_tr(T_K, sig)
sens = {
    "T+10K": lmp_to_tr(T_K+10, sig)/base_tr - 1,
    "T-10K": lmp_to_tr(T_K-10, sig)/base_tr - 1,
    "P+2bar": lmp_to_tr(T_K, hoop(P0+2e5, OD, t0)/1e6)/base_tr - 1,
    "t-0.5mm": lmp_to_tr(T_K, hoop(P0, OD, t0-0.0005)/1e6)/base_tr - 1,
}

# early-warning check for the injected hot band (tube 7)
alert_T = 940.0  # degC alert threshold (typical alert band ~40 K over design)
Tm7 = T_meas[EVENT_TUBE]
roll = np.convolve(Tm7, np.ones(3)/3, mode="same")
warn_idx = np.where((t_days >= EVENT_D0) & (roll > alert_T))[0]
warn_time = t_days[warn_idx[0]] if len(warn_idx) else None
onset_idx = np.where((t_days >= EVENT_D0) & (T_hist[EVENT_TUBE] > alert_T))[0]
onset_time = t_days[onset_idx[0]] if len(onset_idx) else None
cross_idx = np.where(D_true[EVENT_TUBE] >= D_fail)[0]
cross_time = t_days[cross_idx[0]] if len(cross_idx) else None
# detection latency: hours between true event start (EVENT_D0) and warning
latency_h = ((warn_time - EVENT_D0)*24) if warn_time is not None else None
# incremental damage caused by the hot band (tube 7, estimated damage)
D0_at_start = float(D_est[EVENT_TUBE][EVENT_D0])
D0_at_end = float(D_est[EVENT_TUBE][EVENT_D1])
DD_event = D0_at_end - D0_at_start
# baseline damage the tube would have accrued over the same 30 d without the band
D_base = damage_evolution(T7_base, P_hist, t_wall)
D_base_30d = float(D_base[EVENT_D1] - D_base[EVENT_D0])
lead_hours = latency_h

# ------------------------------------------------------------------
# 4. Catalyst module: da/dt = -k0 exp(-Ea/RT) a  (n=1)
# ------------------------------------------------------------------
rate_250 = math.log(2)/5.0  # 1/y for a: 1 -> 0.5 in 5 y
k0_sint = rate_250*math.exp(Ea_sint/(R_g*(T_rxn_C+273.15)))

T_rxn = T_rxn_C + 5*np.sin(2*np.pi*t_days/365.0) + rng.normal(0, 2.0, len(t_days))
EXC_D0, EXC_D1, EXC_DT = 2372, 2402, 15.0
T_rxn[EXC_D0:EXC_D1] += EXC_DT
k0_h = k0_sint/(365.0*24.0)  # convert 1/y -> 1/h
a_true = np.ones(len(t_days))
for k in range(1, len(t_days)):
    r = k0_h*math.exp(-Ea_sint/(R_g*(T_rxn[k]+273.15)))  # 1/h
    a_true[k] = a_true[k-1]*math.exp(-r*dt_day*24.0)

obs_k = np.arange(30, len(t_days), 30)
a_obs = a_true[obs_k] + rng.normal(0, 0.02, len(obs_k))

log_a_obs = np.log(np.clip(a_obs, 1e-3, None))
def log_a_pred(k0):
    k0h = k0/(365.0*24.0)
    lp = np.zeros(len(obs_k)); acc = 0.0; j = 0
    for k in range(1, obs_k[-1]+1):
        r = k0h*math.exp(-Ea_sint/(R_g*(T_rxn[k]+273.15)))  # 1/h
        acc += r*dt_day*24.0
        if k == obs_k[j]: lp[j] = -acc; j += 1
        if j >= len(obs_k): break
    return lp
from scipy.optimize import least_squares
res = least_squares(lambda p: log_a_pred(10**p[0]) - log_a_obs, [14.0], x_scale=[1.0])
k0_fit = float(10**res.x[0])
lp_fit = log_a_pred(k0_fit)
r_cat = float(np.corrcoef(np.exp(lp_fit), a_obs)[0, 1])
rate_true_y = math.log(2)/5.0
rate_fit_y = k0_fit*math.exp(-Ea_sint/(R_g*(T_rxn_C+273.15)))
# rate in 1/y (k0 is in 1/y after fix)

resid = log_a_obs - lp_fit
sig_res = float(np.sqrt(np.mean(resid**2)))
a_now_idx = np.searchsorted(obs_k, 4*365)  # RUL assessed at year 4 (before EOL crossing)
a_now = float(a_obs[a_now_idx])
lp_fit_now = lp_fit[a_now_idx]
rate_now_h = k0_fit/(365.0*24.0)*math.exp(-Ea_sint/(R_g*(T_rxn[obs_k[a_now_idx]]+273.15)))
rate_now = rate_now_h*24.0*365.0  # 1/y
rul_cat = math.log(a_now/A_EOL)/rate_now  # years
rul_hi = math.log(math.exp(math.log(a_now)+1.96*sig_res)/A_EOL)/rate_now
rul_lo = math.log(math.exp(math.log(a_now)-1.96*sig_res)/A_EOL)/rate_now

results = {
    "meta": {
        "purpose": "SYNTHETIC identifiability/verification case study - NOT plant validation",
        "seed": 42, "n_tubes": N_TUBES, "history_years": YEARS, "dt_days": dt_day,
    },
    "creep": {
        "LMP_model": "LMP = 33500 - 3200*log10(sigma_MPa)  [synthetic master curve]",
        "C_LM": C_LM, "hoop_MPa_at_nominal": sig,
        "damage_MAPE_pct_by_T_error": err_table,
        "RUL_MAPE_pct_at_dT10": mape_rul,
        "sensitivity_rel_tr_change": sens,
        "hot_band_event": {"tube": EVENT_TUBE, "dT_K": EVENT_DT, "duration_d": EVENT_D1-EVENT_D0,
                           "alert_T_C": alert_T, "warning_detected": warn_time is not None,
                           "detection_latency_h": latency_h,
                           "delta_D_event": DD_event,
                           "baseline_D_same_period": D_base_30d,
                           "damage_at_event_end": float(D_est[EVENT_TUBE][EVENT_D1])},
    },
    "catalyst": {
        "model": "da/dt = -k0*exp(-Ea/RT)*a, n=1, Ea=150 kJ/mol (fixed, literature-typical)",
        "k0_true": k0_sint, "k0_fitted": k0_fit,
        "rate_err_pct": abs(rate_fit_y-rate_true_y)/rate_true_y*100,
        "rate_true_per_year": rate_true_y, "rate_fitted_per_year": rate_fit_y,
        "trend_pearson_r": r_cat, "resid_sigma_log": sig_res,
        "a_now_month": float(obs_k[a_now_idx]/365.0), "a_now": a_now,
        "RUL_years": rul_cat, "RUL_CI95_years": [rul_lo, rul_hi],
    },
}
with open(f"{OUT}/results.json", "w") as f:
    json.dump(results, f, indent=2)

# ------------------------------------------------------------------
# 5. Figures (clearly captioned as synthetic in the manuscript)
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7,4.2), constrained_layout=True)
for i in range(N_TUBES):
    ax.plot(t_days/365, D_true[i], color="0.8", lw=0.6)
ax.plot(t_days/365, D_true[EVENT_TUBE], color="#B03A2E", lw=1.8, label="tube 7 (injected hot band)")
ax.axhline(D_fail, color="#1F618D", ls="--", lw=1.2, label="failure threshold D = 0.8")
ax.set_xlabel("Operating time (years)"); ax.set_ylabel("Cumulative creep damage, D (-)")
ax.set_title("Synthetic creep damage trajectories (24 tubes, 10-year history)")
ax.legend(loc="upper left", frameon=False)
fig.savefig(f"{OUT}/fig1_creep_damage.png", dpi=200); plt.close(fig)

fig, ax = plt.subplots(figsize=(6.2,4.0), constrained_layout=True)
dT = sorted(int(k) for k in err_table)
ax.plot(dT, [err_table[k] for k in dT], "o-", color="#1F618D")
for k in dT:
    ax.annotate(f"{err_table[k]:.0f}%", (k, err_table[k]), textcoords="offset points", xytext=(6,4), fontsize=9)
ax.set_xlabel("Systematic tube-metal temperature estimation error (K)")
ax.set_ylabel("Damage estimate MAPE (%)")
ax.set_title("Effect of temperature estimation error on creep damage estimates\n(synthetic data, 24 tubes at year 5)")
fig.savefig(f"{OUT}/fig2_temp_error.png", dpi=200); plt.close(fig)

fig, ax = plt.subplots(figsize=(7,4.2), constrained_layout=True)
ax.plot(t_days/365, a_true, color="#1E8449", lw=1.6, label="synthetic true activity")
ax.plot(obs_k/365, a_obs, "o", ms=4, color="#117A65", label="monthly noisy observations")
ax.plot(obs_k/365, np.exp(lp_fit), "--", color="#B03A2E", lw=1.4, label="identified trend (Ea fixed, k0 fitted)")
ax.axhline(A_EOL, color="0.4", ls=":", lw=1.2, label="end-of-life criterion a = 0.50")
ax.set_xlabel("Operating time (years)"); ax.set_ylabel("Relative activity, a (-)")
ax.set_title("Catalyst activity identification on synthetic observations")
ax.legend(loc="lower left", frameon=False, fontsize=9)
fig.savefig(f"{OUT}/fig3_catalyst.png", dpi=200); plt.close(fig)

# Fig 4: integrated twin architecture diagram (matplotlib boxes)
fig, ax = plt.subplots(figsize=(8,4.6), constrained_layout=True)
ax.axis("off")
def box(x, y, w, h, text, fc):
    r = plt.Rectangle((x, y), w, h, fc=fc, ec="#2C3E50", lw=1.2)
    ax.add_patch(r); ax.text(x+w/2, y+h/2, text, ha="center", va="center", fontsize=8.5)
def arrow(x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="->", color="#2C3E50", lw=1.2))
box(0.01, 0.40, 0.16, 0.30, "DCS / OPC-UA\nsignals:\ntemperatures, pressures,\nflows, compositions", "#EAF2F8")
box(0.20, 0.55, 0.20, 0.24, "Data validation\n& preprocessing\n(gap filling, filtering,\nunit consistency)", "#E8F8F5")
box(0.20, 0.20, 0.20, 0.24, "Creep module:\nT_metal estimation,\nBarlow stress,\nLMP + Robinson damage", "#FDF2E9")
box(0.20, 0.68, 0.0, 0.0, "", "none")
box(0.63, 0.55, 0.20, 0.24, "Catalyst module:\nactivity estimation,\nsintering/poisoning\nkinetics, RUL", "#FDF2E9")
box(0.44, 0.36, 0.16, 0.22, "Shared\nearly-warning\nlogic &\nuncertainty", "#F9E79F")
box(0.84, 0.36, 0.15, 0.22, "Operator\ndashboard &\nalerting", "#EAF2F8")
arrow(0.17, 0.55, 0.20, 0.67); arrow(0.17, 0.55, 0.20, 0.32)
arrow(0.40, 0.67, 0.44, 0.50); arrow(0.40, 0.32, 0.44, 0.44)
arrow(0.63, 0.67, 0.70, 0.55)  # catalyst module -> warning (approx.)
arrow(0.60, 0.47, 0.84, 0.47)
ax.set_xlim(0, 1); ax.set_ylim(0, 1)
ax.set_title("Integrated digital twin architecture (schematic)")
fig.savefig(f"{OUT}/fig4_architecture.png", dpi=200); plt.close(fig)

print(json.dumps(results, indent=2))
