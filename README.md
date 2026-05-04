# Curva di Phillips — USA 1948-2023

Analisi empirica della relazione tra inflazione e disoccupazione negli Stati Uniti, con confronto tra la specificazione originale di Phillips (1958) e quella aumentata con le aspettative à la Friedman-Phelps. Il progetto include test di break strutturale per il 1980 (Volcker shock) e una rolling regression che documenta il graduale "flattening" della curva.

---

## Motivazione

La curva di Phillips è uno degli oggetti empirici più discussi della macroeconomia moderna. Nella sua formulazione originale prevede un trade-off stabile tra inflazione e disoccupazione, ma l'evidenza degli anni '70 (stagflazione) e degli ultimi due decenni (curva quasi piatta nonostante il pieno impiego) ha reso necessarie revisioni teoriche profonde.

Questo progetto replica su dati USA mensili 1948-2023 le stime fondamentali della letteratura, mostrando concretamente:

- perché la specificazione originale produce risultati apparentemente paradossali;
- come l'inserimento delle aspettative restituisca il segno teoricamente atteso;
- in che misura la pendenza della curva sia cambiata nel tempo, e perché un singolo break strutturale non riesce a catturarlo.

L'obiettivo non è raggiungere una nuova frontiera di ricerca, ma mostrare un workflow econometrico completo e difendibile su un tema classico.

---

## Dati

| Serie | Codice FRED | Frequenza | Periodo |
|---|---|---|---|
| Consumer Price Index (All Items) | `CPIAUCSL` | Mensile | 1947-01 → 2023 |
| Tasso di disoccupazione civile | `UNRATE` | Mensile | 1948-01 → 2023 |

Fonte: [Federal Reserve Economic Data (FRED)](https://fred.stlouisfed.org/), Federal Reserve Bank of St. Louis.

L'inflazione è calcolata come variazione percentuale anno su anno del CPI (`pct_change(12)`), in linea con la convenzione del Bureau of Labor Statistics. Le serie sono unite sulle date comuni e ripulite da osservazioni mancanti. Il campione finale, dopo il lag di 12 mesi necessario per la specificazione aumentata, conta 924 osservazioni.

---

## Metodologia

### Specificazioni stimate

**Modello base (Phillips 1958):**

$$\pi_t = \alpha + \beta \, u_t + \varepsilon_t$$

**Modello aumentato (Friedman-Phelps):**

$$\pi_t = \alpha + \beta \, u_t + \gamma \, \pi_{t-12} + \varepsilon_t$$

dove $\pi_{t-12}$ è una proxy adattiva delle aspettative di inflazione.

### Errori standard

Si adottano errori standard **HAC (Newey-West)** con `maxlags = 12`. La scelta è motivata da due fatti:

1. la statistica Durbin-Watson sul modello base è prossima a zero (0.023), segnalando autocorrelazione seriale residuale severa;
2. gli errori HC3 (eteroschedasticità-robusti) correggono la varianza ma non l'autocorrelazione, producendo p-value distorti verso il basso.

Il lag 12 cattura la persistenza annuale tipica delle serie macro mensili.

### Test di break strutturale

Il break del 1980 è testato in due modi complementari:

- **stime separate** sui sotto-campioni pre-1980 e post-1980;
- **Chow test** via dummy interagite, con $H_0: \delta = \theta = 0$ nel modello

$$\pi_t = \alpha + \beta \, u_t + \delta \, D_{80} + \theta (u_t \cdot D_{80}) + \gamma \, \pi_{t-12} + \varepsilon_t$$

### Rolling regression

Coefficiente $\beta$ stimato su finestre mobili di 120 mesi (10 anni), per visualizzare l'evoluzione continua del trade-off inflazione-disoccupazione anziché imporre un singolo break discreto.

---

## Risultati principali

I risultati numerici completi sono in `output/risultati_regressioni.txt`.

### Modello base — il paradosso atteso

Sul campione intero il modello originale produce β = +0.130 (p = 0.454, R² = 0.006). Segno positivo e statisticamente nullo: la disoccupazione da sola non spiega nulla dell'inflazione su 75 anni eterogenei. Non è un errore — è omitted variable bias da manuale, e motiva direttamente la specificazione aumentata.

### Modello aumentato — i risultati centrali

L'inserimento dell'inflazione laggata cambia sostanzialmente il quadro:

| | β disoccupazione | p-value | γ inflazione lag | R² |
|---|---|---|---|---|
| Base | +0.130 | 0.454 | — | 0.006 |
| Aumentato | −0.189 | 0.125 | 0.636*** | 0.389 |

Due conclusioni:

**Prima.** Il segno si inverte a −0.189, coerente con la teoria. Il coefficiente non raggiunge la significatività convenzionale (p = 0.125) — con HAC su serie molto persistenti gli standard error sono ampi — ma la direzione è quella attesa.

**Seconda.** Il risultato più robusto è γ = 0.636 (p < 0.001): l'inflazione è altamente persistente. Oltre un terzo dell'inflazione corrente si spiega semplicemente con l'inflazione di un anno fa. Implicazione di policy: un'inflazione alta è difficile da abbattere proprio perché si autoalimenta attraverso le aspettative adattive.

### Break strutturale — un risultato inatteso

La narrativa standard prevede un netto flattening post-1980. Le stime separate restituiscono β = −0.124 (pre-1980) e β = −0.190 (post-1980) — coefficienti quasi identici. Il Chow test lo conferma: F = 0.068, p = 0.935. Non si rifiuta l'ipotesi di stabilità dei parametri neanche lontanamente.

Questo non è un errore di specificazione. Una volta controllato per le aspettative, il trade-off *condizionale* tra inflazione e disoccupazione è rimasto relativamente stabile. Quello che è cambiato dopo il 1980 è il regime delle aspettative — più ancorate, meno volatili — non la pendenza strutturale della curva. Il flattening che si osserva nelle stime *non condizionate* riflette proprio questa differenza.

### Rolling regression — dove il flattening si vede davvero

La finestra mobile di 120 mesi racconta una storia più ricca di qualsiasi test puntuale:

- **Anni '60**: β intorno a −0.7, stabile. La curva funziona.
- **Anni '70**: β risale verso zero. Gli shock petroliferi fanno salire inflazione e disoccupazione insieme, distruggendo la relazione.
- **Intorno al 1980**: β tocca il minimo di −2.3 — il decennio della disinflazione Volcker, in cui abbattere l'inflazione richiedeva recessioni pesantissime.
- **Anni '80-2000**: β risale gradualmente verso −0.5. La curva si appiattisce man mano che le aspettative si ancorano.
- **Anni 2000-oggi**: β oscilla intorno a zero.

Il flattening esiste, ma è un processo graduale durato vent'anni — non un salto discreto al 1980. Questo spiega perché il Chow test non lo cattura: il test cerca un break puntuale dove ce n'è uno strutturale e continuo.

---

## Struttura del progetto

```
phillips-curve/
├── main.py                       # script principale
├── dati/
│   ├── CPIAUCSL.csv              # CPI da FRED
│   └── UNRATE.csv                # tasso disoccupazione da FRED
├── output/
│   ├── serie_storiche.png        # CPI YoY e UNRATE, dual axis
│   ├── scatter.png               # dispersione π vs u, senza retta
│   ├── scatter_ols_base.png      # con retta OLS modello base
│   ├── scatter_pre_post.png      # rette separate pre/post 1980
│   ├── rolling_beta.png          # β su finestra mobile 10 anni
│   └── risultati_regressioni.txt # output completo statsmodels
├── requirements.txt
└── README.md
```

---

## Riproduzione

Requisiti: Python ≥ 3.10.

```bash
# clona il repo
git clone https://github.com/vassilydalbo/phillips-curve.git
cd phillips-curve

# ambiente virtuale
python -m venv venv
source venv/bin/activate      # macOS/Linux
# venv\Scripts\activate       # Windows

# dipendenze
pip install -r requirements.txt

# esegui
python main.py
```

I dati sono inclusi nella cartella `dati/`; non serve API key. Per aggiornare le serie all'ultimo dato disponibile, scaricare i CSV da FRED ai link `CPIAUCSL` e `UNRATE`.

---

## Limiti e possibili estensioni

L'analisi è volutamente parsimoniosa per restare leggibile. Tra i limiti principali:

- **Endogeneità di $u_t$**: una stima IV (con strumenti di domanda aggregata, es. shock di politica monetaria à la Romer-Romer) sarebbe metodologicamente più solida.
- **Aspettative adattive**: il lag dell'inflazione è una proxy povera. Versioni successive potrebbero usare la Michigan Survey of Consumers o la Survey of Professional Forecasters per misure forward-looking.
- **NAIRU costante implicita**: la specificazione assume un tasso naturale di disoccupazione invariante. Estensioni con NAIRU time-varying (filtro di Kalman, output gap CBO) sono naturali.
- **Shock di offerta non controllati**: il modello non distingue tra shock di domanda e di offerta. La stagflazione degli anni '70 era principalmente uno shock di offerta — includerlo come controllo (es. prezzi del petrolio) renderebbe la specificazione più robusta.
- **Solo USA**: replicare l'analisi sull'Area Euro con dati Eurostat è una estensione diretta e di interesse policy.

---

## Riferimenti

- Friedman, M. (1968). *The Role of Monetary Policy*. American Economic Review, 58(1), 1-17.
- Hazell, J., Herreño, J., Nakamura, E., Steinsson, J. (2022). *The Slope of the Phillips Curve: Evidence from U.S. States*. Quarterly Journal of Economics, 137(3).
- Phelps, E. S. (1968). *Money-Wage Dynamics and Labor-Market Equilibrium*. Journal of Political Economy, 76(4).
- Phillips, A. W. (1958). *The Relation Between Unemployment and the Rate of Change of Money Wage Rates in the United Kingdom, 1861-1957*. Economica, 25(100).
- Stock, J. H., Watson, M. W. (2019). *Slack and Cyclically Sensitive Inflation*. NBER Working Paper 25987.

---

## Autore

**Vassily Dal Bo** — Master in Quantitative Economics (QEM), Università Ca' Foscari Venezia.
