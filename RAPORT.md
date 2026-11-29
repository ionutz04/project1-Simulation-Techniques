# Simularea cererilor către un serviciu web de temperatură și umiditate

## 1. Modelul

Serviciul simulat este un site care, la fiecare cerere, returnează temperatura și umiditatea relativă din momentul cererii. Codul se află în [1stPart/main.py](1stPart/main.py).

- **Sosirea cererilor.** `requests_generator` generează un proces Poisson cu rata λ = 0,7 cereri/s, pe o fereastră de 600 s. Pentru fiecare cerere, timpul de procesare urmează o distribuție Gamma(k = 2, θ = 0,5), deci are media de 1 s.
- **Temperatura.** `temperature(ts)` combină un ciclu sezonier (minim la jumătatea lui ianuarie, maxim la jumătatea lui iulie) cu un ciclu zi/noapte (minim pe la ora 5, maxim pe la ora 15). Peste ele se adaugă un „zgomot meteo” lent, fixat de seed.
- **Umiditatea.** `humidity(ts)` pornește de la cantitatea de vapori din aer (mixing ratio *w*), care variază lent: aproximativ 3,5 g/kg iarna și 9 g/kg vara.
  - Aerul uscat și vaporii sunt tratați ca gaze ideale. Cu legea lui Dalton, la presiunea de la nivelul mării P = 101 325 Pa, presiunea parțială a vaporilor este e = w·P / (0,622 + w).
  - Umiditatea relativă este RH = 100 · e / e_s(T), unde e_s(T) este presiunea de saturație dată de formula Magnus.
  - Deoarece e_s crește aproape exponențial cu temperatura, iar *w* se schimbă lent, umiditatea relativă scade când temperatura crește.
- **Serverul.** Cererile sunt servite în ordinea sosirii (FIFO) de *c* servere identice. O cerere este preluată de primul server liber, iar dacă toate serverele sunt ocupate, așteaptă.
- **Paralelizarea (MPI).** Cele 2 × 100 de replicări sunt împărțite între procese în mod round-robin: procesul `r` rulează replicările `r, r + size, …`. Procesul 0 colectează rezultatele cu `comm.gather`, calculează statisticile și salvează `results.json`.

Rulare:

```bash
mpirun -n 4 python 1stPart/main.py
python 1stPart/plots.py
```

## 2. Cum sunt obținute temperatura și umiditatea pentru fiecare cerere

### Grafic 1: o singură replicare, cerere cu cerere

![Valori per cerere](figures/requests_trace.png)

Graficul arată replicarea 50 (start 1 iulie 2026, 06:00 UTC, 435 de cereri).

- Fiecare punct din primele două panouri este valoarea pe care site-ul a returnat-o unei cereri.
- Temperatura crește încet, dimineața, de la 15,56 la 15,74 °C. În același timp, umiditatea scade de la 78,6 la 77,8 %.
- În 10 minute variația este mică. Valorile apar în trepte deoarece sunt rotunjite la 2 zecimale.
- Al treilea panou arată timpul de așteptare al fiecărei cereri în cele două scenarii comparate mai jos.

### Grafic 2: toate cele 41 680 de cereri din cele 100 de replicări

![Temperatura vs umiditate](figures/temp_vs_humidity.png)

- Fiecare replicare pornește la alt moment al anului (start = 1 ian. 2026 + 87·i ore). Astfel, cererile acoperă toate anotimpurile și orele.
- Se vede clar relația inversă dintre temperatură și umiditate.
- Iarna, la temperaturi sub aproximativ 3 °C, aerul ajunge la saturație și umiditatea este limitată la 100 % (ceață).

### Grafic 3: ce ar returna site-ul de-a lungul unei zile (15 iulie)

![Ciclu zilnic](figures/daily_cycle.png)

Temperatura și umiditatea sunt în antifază: umiditatea este maximă în jurul minimului termic, adică dimineața devreme, și minimă după-amiaza.

## 3. Compararea a două scenarii

### 3.1. Scenariile

Cele două scenarii diferă printr-un singur factor: **numărul de servere care procesează cererile.**

| | Scenariul A | Scenariul B |
|---|---|---|
| Servere | **1** | **2** |
| Trafic | λ = 0,7 cereri/s | λ = 0,7 cereri/s |
| Timp de procesare | Gamma(2; 0,5), medie 1 s | Gamma(2; 0,5), medie 1 s |
| Durata unei replicări | 600 s | 600 s |
| Replicări | 100 | 100 |

**Inițializarea replicărilor.** Replicarea *i* (i = 0…99) folosește un generator propriu, `random.Random(i)`, cu seed explicit.

Ambele scenarii folosesc aceleași seed-uri (*common random numbers*). Replicarea *i* din A și replicarea *i* din B primesc exact aceleași cereri, cu aceiași timpi de procesare. Diferența dintre ele vine deci numai din numărul de servere, iar rezultatele pot fi comparate pe perechi.

### 3.2. Indicatorii de performanță

Toți indicatorii sunt calculați **separat în fiecare replicare**:

| Indicator | Semnificație |
|---|---|
| `avg_wait` | timpul mediu de așteptare în coadă al unei cereri (s): **indicatorul principal** |
| `max_wait` | cea mai lungă așteptare din replicare (s) |
| `p_wait` | fracțiunea de cereri care au trebuit să aștepte |
| `utilization` | gradul de ocupare al serverelor |

### 3.3. Rezultate (m = 100 de replicări pe scenariu)

Formulele folosite:

- SE = s / √m
- RSE = 100 · SE / |X̄|
- IC 95 % = X̄ ± 1,96 · SE

| Indicator | Scenariu | Media | SD | SE | RSE (%) | IC 95 % |
|---|---|---|---|---|---|---|
| **avg_wait (s)** | A: 1 server | **1,6860** | 0,5982 | 0,0598 | 3,55 | [1,5688; 1,8033] |
| **avg_wait (s)** | B: 2 servere | **0,1037** | 0,0335 | 0,0034 | 3,23 | [0,0971; 0,1102] |
| max_wait (s) | A: 1 server | 10,1173 | 3,1810 | 0,3181 | 3,14 | [9,4938; 10,7408] |
| max_wait (s) | B: 2 servere | 2,2573 | 0,5797 | 0,0580 | 2,57 | [2,1437; 2,3709] |
| p_wait | A: 1 server | 0,6886 | 0,0541 | 0,0054 | 0,79 | [0,6780; 0,6992] |
| p_wait | B: 2 servere | 0,1749 | 0,0324 | 0,0032 | 1,85 | [0,1686; 0,1813] |
| utilization | A: 1 server | 0,6929 | 0,0469 | 0,0047 | 0,68 | [0,6837; 0,7020] |
| utilization | B: 2 servere | 0,3472 | 0,0238 | 0,0024 | 0,68 | [0,3425; 0,3518] |

Toate mediile sunt nenule și suficient de departe de zero, așa că RSE are sens pentru fiecare indicator.

**Diferența pe perechi (A − B).** Diferența este calculată pentru fiecare replicare, apoi i se aplică aceleași formule:

| Indicator | Media diferenței | SD | SE | IC 95 % |
|---|---|---|---|---|
| avg_wait (s) | 1,5823 | 0,5716 | 0,0572 | [1,4703; 1,6944] |
| max_wait (s) | 7,8600 | 2,9491 | 0,2949 | [7,2820; 8,4380] |
| p_wait | 0,5136 | 0,0337 | 0,0034 | [0,5070; 0,5202] |
| utilization | 0,3457 | 0,0232 | 0,0023 | [0,3411; 0,3502] |

![Comparația scenariilor](figures/scenario_comparison.png)

Temperatura și umiditatea returnate sunt identice în cele două scenarii: medie 11,08 °C și 75,07 % pe toate replicările. Numărul de servere schimbă doar *cât de repede* răspunde site-ul, nu *ce* răspunde.

### 3.4. Concluzia practică

Al doilea server reduce timpul mediu de așteptare de la aproximativ 1,69 s la aproximativ 0,10 s, adică cu 94 %. Așteptarea maximă dintr-o fereastră de 10 minute scade de la aproximativ 10 s la aproximativ 2,3 s. Ponderea cererilor care așteaptă scade de la 69 % la 17 %.

Dacă timpii de răspuns de câteva secunde sunt inacceptabili pentru utilizatori, al doilea server merită. Dacă serviciul este rar folosit și costul contează, un singur server este încă stabil: ocuparea lui este de 69 %, sub 100 %.

## 4. Ce este o replicare și de ce observațiile dintr-o replicare nu sunt independente

**O replicare** este o rulare completă și independentă a experimentului: aceeași configurație a modelului, aceeași durată (600 s), dar cu propriul flux de numere aleatoare, pornit dintr-un seed explicit (`random.Random(i)`).

- Replicarea pornește dintr-o stare inițială cunoscută: coada este goală și serverele sunt libere.
- Din fiecare replicare se obține **o singură valoare** pentru fiecare indicator, de exemplu `avg_wait`.
- Seed-urile diferă și replicările nu își transmit nicio stare. De aceea, cele *m* valori pot fi considerate independente și identic distribuite. Doar în această situație sunt valide formulele SE = s/√m și IC 95 %.

**Observațiile din interiorul unei singure replicări nu sunt independente.** Timpul de așteptare al cererii *n + 1* depinde direct de cel al cererii *n* (relația lui Lindley):

W₍ₙ₊₁₎ = max(0, Wₙ + Sₙ − Aₙ₊₁)

Dacă o cerere a așteptat mult, și următoarea va aștepta probabil mult. Panoul de jos din Graficul 1 arată exact acest lucru: așteptările apar în „valuri”, în jurul secundelor 140–170 și 470–530, nu ca puncte împrăștiate aleator.

Același lucru este valabil pentru temperatura și umiditatea returnate: în aceeași replicare sunt practic constante, deoarece cererile sunt apropiate în timp.

Dacă am trata cele aproximativ 400 de așteptări dintr-o replicare ca 400 de observații independente, SE ar ieși mult prea mic, iar intervalul de încredere ar fi fals de îngust. De aceea, indicatorul este calculat în fiecare replicare, iar inferența statistică se face între replicări.

## 5. Întrebarea de interpretare

**Ce s-a îmbunătățit.** În scenariul B, toți indicatorii de calitate a serviciului s-au îmbunătățit:

- așteptarea medie a scăzut de aproximativ 16 ori;
- așteptarea maximă a scăzut de aproximativ 4,5 ori;
- doar 17 % dintre cereri mai așteaptă, față de 69 %;
- variabilitatea între replicări a scăzut și ea (SD-ul lui `avg_wait` a scăzut de la 0,60 la 0,03), deci comportamentul este mult mai previzibil.

**Ce a devenit mai problematic.** Ocuparea fiecărui server a scăzut la 35 %. Cu alte cuvinte, aproximativ două treimi din capacitatea plătită stă nefolosită, iar costul de infrastructură se dublează pentru același trafic. Câștigul în secunde este mare față de A, dar este obținut pe o încărcare moderată (ρ = 0,7). La trafic mai mic, beneficiul absolut ar fi mult mai mic.

**Cât din diferență este relevant practic și cât este variație aleatoare.**

- Diferența medie la `avg_wait` este de 1,58 s, cu IC 95 % [1,47; 1,69] s. Eroarea standard a diferenței este 0,057 s, de aproximativ 28 de ori mai mică decât diferența însăși.
- Intervalul de încredere este departe de 0. Prin urmare, diferența **nu** poate fi pusă pe seama variației aleatoare a simulării. Incertitudinea statistică afectează doar a doua zecimală a estimării.
- Variația aleatoare *între replicări* este totuși mare: în A, `avg_wait` merge de la aproximativ 0,8 s până la aproximativ 3,5 s, în funcție de cum cad sosirile. Asta nu schimbă concluzia, dar arată că o singură replicare (sau o singură zi de măsurători reale) poate da o imagine foarte diferită de medie.
- Dacă diferența este *relevantă practic* depinde de prag. Pentru un serviciu web, o așteptare medie de 1,7 s și vârfuri de 10 s se simt clar, în timp ce 0,1 s nu se observă. Cea mai relevantă îmbunătățire este scăderea vârfurilor (`max_wait`: −7,9 s, IC [7,3; 8,4] s), nu doar a mediei.
- Folosirea acelorași seed-uri în ambele scenarii (*common random numbers*) a redus incertitudinea diferenței. SD-ul diferenței (0,57) este mai mic decât SD-ul lui A (0,60), deoarece variația comună dată de sosiri se anulează în diferență.
