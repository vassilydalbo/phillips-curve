"""
==============================================================================
CURVA DI PHILLIPS — USA 1948-2023
==============================================================================

Analisi empirica della relazione inflazione-disoccupazione negli Stati Uniti.
La specificazione di partenza segue Phillips (1958), ma viene aumentata con
le aspettative di inflazione (proxy: lag 12 mesi) come da letteratura
post-Friedman/Phelps.

Dati:
    - CPI All Items (CPIAUCSL), fonte FRED
    - Tasso di disoccupazione (UNRATE), fonte FRED
    - Frequenza mensile, periodo 1948-2023

Output:
    - output/serie_storiche.png
    - output/scatter.png
    - output/scatter_ols_base.png
    - output/scatter_pre_post.png
    - output/rolling_beta.png
    - output/risultati_regressioni.txt
==============================================================================
"""

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.api as sm

# Impostazioni grafiche di base
plt.rcParams.update({
    'figure.dpi': 100,
    'savefig.dpi': 150,
    'savefig.bbox': 'tight',
    'font.size': 11,
})

OUTPUT_DIR = 'output'
os.makedirs(OUTPUT_DIR, exist_ok=True)


# ─────────────────────────────────────────────────────────────────────────────
# 1. CARICAMENTO E PULIZIA DATI
# ─────────────────────────────────────────────────────────────────────────────

def carica_serie(path: str, colonna_valore: str) -> pd.Series:
    """Carica una serie FRED in formato CSV e ritorna una Series indicizzata
    per data. Tenere il loading in una funzione evita ripetizioni e rende
    facile cambiare fonte dati in futuro (es. passare a fredapi)."""
    df = pd.read_csv(path, index_col='observation_date', parse_dates=True)
    return df[colonna_valore]


cpi = carica_serie('dati/CPIAUCSL.csv', 'CPIAUCSL')
unrate = carica_serie('dati/UNRATE.csv', 'UNRATE')

# Inflazione = variazione percentuale anno su anno del CPI.
# Si usa pct_change(12) perché i dati sono mensili: confrontiamo ogni mese
# con lo stesso mese dell'anno precedente, che è la convenzione standard
# usata da BLS e dalla maggior parte delle banche centrali.
inflazione = cpi.pct_change(12) * 100

# Unione delle due serie sulle date comuni
df = pd.concat([inflazione.rename('inflazione'),
                unrate.rename('disoccupazione')], axis=1).dropna()

# Genero qui il lag dell'inflazione, che servirà come proxy delle aspettative
# nel modello aumentato (vedi sezione 3).
df['inflazione_lag12'] = df['inflazione'].shift(12)

# Dummy strutturale per il break del 1980 (Volcker disinflation)
df['post1980'] = (df.index >= '1980-01-01').astype(int)

print(f"Campione: {df.index.min().date()} → {df.index.max().date()}")
print(f"Osservazioni: {len(df)}")


# ─────────────────────────────────────────────────────────────────────────────
# 2. ANALISI ESPLORATIVA — GRAFICI DESCRITTIVI
# ─────────────────────────────────────────────────────────────────────────────
# IMPORTANTE: savefig() PRIMA di show(), altrimenti il file salvato è vuoto.
# show() chiude la figura e libera la memoria, quindi qualsiasi salvataggio
# successivo opera su una figura inesistente.

# 2.1 Serie storiche dual-axis
fig, ax1 = plt.subplots(figsize=(14, 6))
ax1.plot(df.index, df['inflazione'], color='steelblue', linewidth=1.2,
         label='Inflazione (YoY %)')
ax1.set_xlabel('Anno')
ax1.set_ylabel('Inflazione (%)', color='steelblue')
ax1.tick_params(axis='y', labelcolor='steelblue')
ax1.axhline(0, color='gray', linestyle=':', linewidth=0.8)

ax2 = ax1.twinx()
ax2.plot(df.index, df['disoccupazione'], color='firebrick', linewidth=1.2,
         label='Disoccupazione (%)')
ax2.set_ylabel('Disoccupazione (%)', color='firebrick')
ax2.tick_params(axis='y', labelcolor='firebrick')

# Evidenzio il break del 1980 — separa visivamente i due regimi monetari
ax1.axvline(pd.Timestamp('1980-01-01'), color='black', linestyle='--',
            alpha=0.5, linewidth=0.8)
ax1.text(pd.Timestamp('1980-06-01'), ax1.get_ylim()[1]*0.92,
         'Volcker shock', fontsize=9, alpha=0.7)

plt.title('Inflazione e disoccupazione — USA 1948-2023')
plt.savefig(f'{OUTPUT_DIR}/serie_storiche.png')
plt.show()


# 2.2 Scatter plot base (senza retta)
plt.figure(figsize=(8, 6))
plt.scatter(df['disoccupazione'], df['inflazione'],
            alpha=0.3, color='steelblue', edgecolors='none')
plt.xlabel('Disoccupazione (%)')
plt.ylabel('Inflazione (%)')
plt.title('Curva di Phillips — USA 1948-2023')
plt.axhline(0, color='gray', linestyle='--', linewidth=0.8)
plt.savefig(f'{OUTPUT_DIR}/scatter.png')
plt.show()


# ─────────────────────────────────────────────────────────────────────────────
# 3. STIMA OLS — DUE SPECIFICAZIONI
# ─────────────────────────────────────────────────────────────────────────────
# Confrontiamo:
#   (A) Phillips originale:    π_t = α + β·u_t + ε_t
#   (B) Phillips aumentata:    π_t = α + β·u_t + γ·π_{t-12} + ε_t
#
# La (B) è quella econometricamente difendibile dopo Friedman-Phelps (1968):
# l'inflazione laggata è una proxy delle aspettative adattive. Senza questo
# termine, il modello soffre di omitted variable bias serio.
#
# Errori standard: HAC (Newey-West) con lag 12. Lo si usa perché:
#   - i dati sono mensili e il Durbin-Watson sul modello base era 0.025,
#     segnale di forte autocorrelazione seriale residuale;
#   - HC3 corregge solo l'eteroschedasticità, non l'autocorrelazione;
#   - il lag 12 cattura la persistenza annuale tipica delle serie macro.

# Drop dei NaN dovuti al lag (i primi 12 mesi)
df_reg = df.dropna(subset=['inflazione_lag12']).copy()

cov_kw = {'cov_type': 'HAC', 'cov_kwds': {'maxlags': 12}}


def stima_ols(dati: pd.DataFrame, regressori: list, etichetta: str):
    """Stima OLS con errori HAC e ritorna i risultati."""
    X = sm.add_constant(dati[regressori])
    y = dati['inflazione']
    model = sm.OLS(y, X).fit(**cov_kw)
    print(f"\n=== {etichetta} ===")
    print(model.summary())
    return model


# (A) Specificazione originale
res_base = stima_ols(df_reg, ['disoccupazione'],
                     'OLS BASE — Phillips originale (campione intero)')

# (B) Specificazione aumentata con aspettative
res_aug = stima_ols(df_reg, ['disoccupazione', 'inflazione_lag12'],
                    'OLS AUMENTATA — Expectations-augmented Phillips')


# ─────────────────────────────────────────────────────────────────────────────
# 4. BREAK STRUTTURALE: PRE vs POST 1980
# ─────────────────────────────────────────────────────────────────────────────
# Il 1980 segna l'inizio del mandato Volcker e il passaggio a una politica
# monetaria orientata al controllo dell'inflazione. La domanda è: la curva
# di Phillips si è "appiattita" dopo? Lo verifichiamo in due modi.

# 4.1 Stime separate sui due sotto-campioni (specificazione aumentata)
df_pre = df_reg[df_reg.index < '1980-01-01']
df_post = df_reg[df_reg.index >= '1980-01-01']

res_pre = stima_ols(df_pre, ['disoccupazione', 'inflazione_lag12'],
                    'PRE-1980 (modello aumentato)')
res_post = stima_ols(df_post, ['disoccupazione', 'inflazione_lag12'],
                     'POST-1980 (modello aumentato)')

# 4.2 Test di Chow via dummy interagite
# Stimiamo: π = α + β·u + δ·D80 + θ·(u·D80) + γ·π_lag + ε
# L'ipotesi nulla "nessun break sui parametri di disoccupazione" è δ=θ=0.
df_reg['u_x_post'] = df_reg['disoccupazione'] * df_reg['post1980']
X_chow = sm.add_constant(df_reg[['disoccupazione', 'post1980',
                                  'u_x_post', 'inflazione_lag12']])
res_chow = sm.OLS(df_reg['inflazione'], X_chow).fit(**cov_kw)

# F-test congiunto sulle dummy
chow_test = res_chow.f_test('post1980 = 0, u_x_post = 0')
print(f"\n=== TEST DI CHOW — break strutturale 1980 ===")
print(f"F-statistic: {float(chow_test.fvalue):.3f}")
print(f"p-value:     {float(chow_test.pvalue):.6f}")


# ─────────────────────────────────────────────────────────────────────────────
# 5. ROLLING REGRESSION — Β NEL TEMPO
# ─────────────────────────────────────────────────────────────────────────────
# Visualizzare come il coefficiente di pendenza cambia nel tempo è molto più
# informativo della singola dummy 1980. Usiamo finestre di 10 anni (120 mesi).

WINDOW = 120
beta_rolling = []
date_rolling = []

for i in range(len(df_reg) - WINDOW + 1):
    window_data = df_reg.iloc[i:i + WINDOW]
    X_w = sm.add_constant(window_data[['disoccupazione', 'inflazione_lag12']])
    try:
        m = sm.OLS(window_data['inflazione'], X_w).fit()
        beta_rolling.append(m.params['disoccupazione'])
        date_rolling.append(window_data.index[-1])  # data finale della finestra
    except Exception:
        # In rari casi (es. matrice singolare) saltiamo la finestra
        continue

rolling = pd.Series(beta_rolling, index=date_rolling)

plt.figure(figsize=(14, 5))
plt.plot(rolling.index, rolling.values, color='darkgreen', linewidth=1.5)
plt.axhline(0, color='gray', linestyle='--', linewidth=0.8)
plt.axvline(pd.Timestamp('1980-01-01'), color='black', linestyle='--',
            alpha=0.5, label='Volcker shock')
plt.title(f'Coefficiente sulla disoccupazione — finestra mobile {WINDOW} mesi')
plt.xlabel('Anno')
plt.ylabel('β (disoccupazione)')
plt.legend()
plt.savefig(f'{OUTPUT_DIR}/rolling_beta.png')
plt.show()


# ─────────────────────────────────────────────────────────────────────────────
# 6. GRAFICI DELLE REGRESSIONI
# ─────────────────────────────────────────────────────────────────────────────

# 6.1 Scatter con retta OLS base (modello originale, campione intero)
plt.figure(figsize=(8, 6))
plt.scatter(df_reg['disoccupazione'], df_reg['inflazione'],
            alpha=0.3, color='steelblue', edgecolors='none')
x_grid = np.linspace(df_reg['disoccupazione'].min(),
                     df_reg['disoccupazione'].max(), 100)
y_grid = res_base.params['const'] + res_base.params['disoccupazione'] * x_grid
plt.plot(x_grid, y_grid, color='red', linewidth=2, label='OLS base')
plt.xlabel('Disoccupazione (%)')
plt.ylabel('Inflazione (%)')
plt.title('Curva di Phillips — OLS sull\'intero campione')
plt.axhline(0, color='gray', linestyle='--', linewidth=0.8)
plt.legend()
plt.savefig(f'{OUTPUT_DIR}/scatter_ols_base.png')
plt.show()


# 6.2 Scatter pre/post 1980
plt.figure(figsize=(8, 6))
plt.scatter(df_pre['disoccupazione'], df_pre['inflazione'],
            alpha=0.4, color='steelblue', edgecolors='none', label='Pre-1980')
plt.scatter(df_post['disoccupazione'], df_post['inflazione'],
            alpha=0.4, color='darkorange', edgecolors='none', label='Post-1980')

# Per le rette uso il modello aumentato, ma per visualizzarle in 2D devo fissare
# inflazione_lag12 al suo valore medio nel sottocampione (ceteris paribus).
def retta_aumentata(model, x_grid, lag_mean):
    return (model.params['const']
            + model.params['disoccupazione'] * x_grid
            + model.params['inflazione_lag12'] * lag_mean)

x_pre = np.linspace(df_pre['disoccupazione'].min(),
                    df_pre['disoccupazione'].max(), 100)
plt.plot(x_pre, retta_aumentata(res_pre, x_pre,
                                df_pre['inflazione_lag12'].mean()),
         color='steelblue', linewidth=2, label='OLS aumentato pre-1980')

x_post = np.linspace(df_post['disoccupazione'].min(),
                     df_post['disoccupazione'].max(), 100)
plt.plot(x_post, retta_aumentata(res_post, x_post,
                                 df_post['inflazione_lag12'].mean()),
         color='darkorange', linewidth=2, label='OLS aumentato post-1980')

plt.xlabel('Disoccupazione (%)')
plt.ylabel('Inflazione (%)')
plt.title('Curva di Phillips — break del 1980')
plt.axhline(0, color='gray', linestyle='--', linewidth=0.8)
plt.legend()
plt.savefig(f'{OUTPUT_DIR}/scatter_pre_post.png')
plt.show()


# ─────────────────────────────────────────────────────────────────────────────
# 7. SINTESI E SALVATAGGIO RISULTATI
# ─────────────────────────────────────────────────────────────────────────────

sintesi = pd.DataFrame({
    'modello': ['Base (intero)', 'Aumentato (intero)',
                'Aumentato pre-1980', 'Aumentato post-1980'],
    'β disoccupazione': [res_base.params['disoccupazione'],
                         res_aug.params['disoccupazione'],
                         res_pre.params['disoccupazione'],
                         res_post.params['disoccupazione']],
    'p-value β': [res_base.pvalues['disoccupazione'],
                  res_aug.pvalues['disoccupazione'],
                  res_pre.pvalues['disoccupazione'],
                  res_post.pvalues['disoccupazione']],
    'R²': [res_base.rsquared, res_aug.rsquared,
           res_pre.rsquared, res_post.rsquared],
    'N': [int(res_base.nobs), int(res_aug.nobs),
          int(res_pre.nobs), int(res_post.nobs)],
})
print("\n\n=== SINTESI RISULTATI ===")
print(sintesi.to_string(index=False, float_format='%.4f'))


# Salvataggio completo su file
with open(f'{OUTPUT_DIR}/risultati_regressioni.txt', 'w') as f:
    f.write("=" * 78 + "\n")
    f.write("ANALISI CURVA DI PHILLIPS — USA 1948-2023\n")
    f.write("=" * 78 + "\n\n")
    f.write(f"Campione: {df.index.min().date()} → {df.index.max().date()}\n")
    f.write(f"Osservazioni effettive (post-lag): {len(df_reg)}\n\n")

    sezioni = [
        ("1. OLS BASE — Phillips originale", res_base),
        ("2. OLS AUMENTATA — con inflazione laggata", res_aug),
        ("3. PRE-1980 (aumentata)", res_pre),
        ("4. POST-1980 (aumentata)", res_post),
        ("5. CHOW TEST — modello con dummy interagite", res_chow),
    ]
    for titolo, model in sezioni:
        f.write("─" * 78 + "\n")
        f.write(titolo + "\n")
        f.write("─" * 78 + "\n")
        f.write(model.summary().as_text())
        f.write("\n\n")

    f.write("─" * 78 + "\n")
    f.write("TEST DI CHOW (H0: nessun break su intercetta e pendenza nel 1980)\n")
    f.write("─" * 78 + "\n")
    f.write(f"F-statistic: {float(chow_test.fvalue):.3f}\n")
    f.write(f"p-value:     {float(chow_test.pvalue):.6f}\n\n")

    f.write("─" * 78 + "\n")
    f.write("SINTESI COMPARATA\n")
    f.write("─" * 78 + "\n")
    f.write(sintesi.to_string(index=False, float_format='%.4f'))
    f.write("\n")

print(f"\nRisultati salvati in {OUTPUT_DIR}/risultati_regressioni.txt")


# ─────────────────────────────────────────────────────────────────────────────
# 8. INTERPRETAZIONE
# ─────────────────────────────────────────────────────────────────────────────
# Letture chiave dei risultati (da rivedere dopo l'esecuzione):
#
# • Modello base: β positivo e statisticamente debole. Risultato apparentemente
#   contro-intuitivo, ma atteso: senza controllare per le aspettative, il
#   modello cattura la correlazione spuria tra periodi di alta inflazione e
#   alta disoccupazione (anni '70, stagflazione).
#
# • Modello aumentato: una volta inserito π_{t-12}, il segno di β tipicamente
#   diventa negativo e significativo — coerente con la teoria.
#
# • Pre vs post-1980: la pendenza si appiattisce notevolmente dopo Volcker.
#   Questo è il famoso "flattening" della Phillips curve, ampiamente discusso
#   in letteratura (Stock-Watson 2019, Hazell et al. 2022).
#
# • Rolling β: la lettura visiva è più ricca della singola dummy, mostra che
#   il flattening è graduale, non un salto netto al 1980.
#
# Limiti dell'analisi:
#   - Endogeneità potenziale di u_t (problema classico, richiederebbe IV).
#   - Aspettative adattive (lag) sono una proxy povera; meglio survey-based
#     (Michigan Survey) o forward-looking (SPF).
#   - NAIRU time-varying non considerata.
# ─────────────────────────────────────────────────────────────────────────────
