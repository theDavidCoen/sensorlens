# Copertura della tabella del potere risolvente

Generato: 2026-11-13T11:14:23+01:00 (orario locale della macchina).
Tabella: versione 1.0.0, fonti consultate il 2026-11-13.
Catalogo: `lenses.json`, aggiornato il 2026-11-10, 1823 obiettivi.

## Sintesi

- Obiettivi coperti: **64/1823** (3.51%).
- Obiettivi senza dato: 1759.
- Match dubbi esclusi: 0 (in dubbio, nessun abbinamento).
- Voci della tabella: 67, di cui 64 con almeno un match RCE e 3 senza corrispondenza nel catalogo usato.

Un obiettivo e' «coperto» se esiste un abbinamento confermato (nome normalizzato uguale a un alias, oppure stessa serie, focale, apertura e insieme di suffissi, con brand compatibile). Non si usano somiglianze approssimate.

## Per marca

| Marca | In catalogo | Coperti |
| --- | ---: | ---: |
| Sigma | 269 | 0 |
| Nikon | 194 | 1 |
| Canon | 188 | 0 |
| Samyang | 132 | 0 |
| Tamron | 126 | 0 |
| Sony | 94 | 0 |
| Viltrox | 72 | 0 |
| Fujifilm | 65 | 56 |
| 7Artisans | 63 | 0 |
| Leica | 61 | 0 |
| TTArtisan | 57 | 0 |
| Panasonic | 54 | 0 |
| Pentax | 52 | 0 |
| Meike | 50 | 0 |
| Tokina | 46 | 0 |
| Voigtländer | 43 | 0 |
| Zeiss | 42 | 0 |
| Olympus | 39 | 0 |
| Laowa | 38 | 0 |
| Sirui | 25 | 0 |
| Hasselblad | 22 | 7 |
| OM System | 13 | 0 |
| Yongnuo | 11 | 0 |
| AstrHori | 10 | 0 |

_Nelle sole marche con almeno un coperto, o con almeno 10 obiettivi in catalogo._

## Per tipo di affermazione (righe RCE abbinate)

| Tipo | Righe RCE |
| --- | ---: |
| `fujifilm_xf_40mp_list:listed` | 21 |
| `fujifilm_xf_40mp_list:not_listed` | 18 |
| `manufacturer_design_resolution:designed_for_100mp` | 7 |
| `manufacturer_design_resolution:designed_for_over_100mp` | 17 |
| `manufacturer_design_resolution:designed_for_over_100mp_individual` | 4 |
| `manufacturer_design_resolution:resolving_power_for_45_7mp` | 1 |

## Esempi verificati: XF 23mm f/1.4 nuova e precedente

- Nuova XF23mmF1.4 R LM WR: nessun match nel catalogo (inaspettato se il catalogo la contiene).
- Precedente (non in elenco): catalogo «Fujifilm XF 23mm f/1.4 R» → `fuji-xf23mmf1.4-r` (exact).

## Voci della tabella senza un obiettivo RCE

- `fuji-xf33mmf1.4-r-lm-wr`: FUJINON XF33mmF1.4 R LM WR
- `fuji-gf30mmf5.6-t-s`: FUJINON GF30mmF5.6 T/S
- `hb-xcd-20-35e`: Hasselblad XCD 3,2-4,5/20-35E

## Match dubbi esclusi

Nessuno. I casi potenzialmente ambigui (XF 23mm nuova/vecchia, 16-55 e 16-55 II, 56mm R / R WR / R APD, 27mm e 27mm R WR) risultano distinti.

## Limite

La copertura e' bassa in valore assoluto perche' la regola e' ferma: solo fonti ufficiali esplicite, niente stime. La maggior parte del catalogo usato RCE (Sigma, Canon, Sony, Tamron, ottiche a fuoco manuale, ecc.) non ha una dichiarazione numerata di progetto verificata in questa versione. Per quelli la card deve scrivere «Dato non disponibile».

