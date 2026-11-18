# Potere risolvente dell'obiettivo

Una guida per chi cerca la «risoluzione in megapixel della lente»: cosa misura davvero un obiettivo, perche' non ha megapixel propri, come leggere i Perceptual Megapixels di DxOMark, che rapporto c'e' con la densita' di pixel del sensore, e quando entra in gioco la diffrazione.

Le fonti sono citate e collegate in fondo. Questa pagina non sostituisce una misura di laboratorio sull'ottica che avete in mano.

## L'obiettivo non ha megapixel

I megapixel sono una proprieta' del sensore, non dell'obiettivo. Un sensore da 40 MP ha circa 40 milioni di fotositi; un obiettivo non ne ha nessuno. Quello che l'ottica fa e' formare, sul piano focale, un'immagine con un certo contrasto a certe frequenze spaziali (dettagli fini o grossolani). Se quel contrasto e' alto alle frequenze che il sensore e' in grado di campionare, vedrete gran parte dei 40 MP. Se e' basso, l'immagine sara' meno nitida di quanto il conteggio dei pixel lascerebbe sperare, anche se qualche dettaglio in piu' rispetto a un sensore meno denso di solito resta.

Dire «questo obiettivo ha 40 megapixel» e' quindi una scorciatoia fuorviante. Si puo' dire, quando una fonte lo dichiara in modo esplicito, che un'ottica e' progettata o consigliata per un certo tipo di sensore (formato e numero di pixel). In assenza di una fonte, non si puo' inventare un numero.

## Cos'e' il potere risolvente: MTF e lp/mm

Il potere risolvente di un sistema ottico e' la sua capacita' di tenere distinti dettagli ravvicinati. In ottica si descrive di solito con la funzione di trasferimento della modulazione (MTF): quanto contrasto l'obiettivo conserva, al variare della frequenza spaziale, misurata in coppie di linee per millimetro (lp/mm). A 10 lp/mm si guarda il contrasto sui dettagli grandi; a 30 o 40 lp/mm si guarda il contrasto sui dettagli fini.

I produttori pubblicano curve MTF sulle schede delle ottiche. Fujifilm, per la linea GF, indica che quelle curve sono tracciate a 40 e 20 lp/mm, una frequenza piu' alta di quella usata di solito per il 35 mm, e scrive che «tutte le ottiche GF dovranno superare questo standard» ([Changing the game at Photokina 2016](https://www.fujifilm-x.com/global/stories/changing-the-game-at-photokina-2016/), 21 settembre 2016). Nello stesso articolo, e in [GFX Technologies #3](https://www.fujifilm-x.com/global/stories/gfx-technologies-3/) (7 marzo 2017), Fujifilm afferma che le GF sono progettate per lavorare con sensori fino a 100 MP o oltre.

Attenzione: passare da una curva MTF a un giudizio del tipo «questa ottica e' adatta a N megapixel» richiede di scegliere una soglia di contrasto, un punto del fotogramma, un diaframma e una frequenza da confrontare con il Nyquist del sensore. E' un'interpretazione, non un dato. Per questo SensorLens non usa le MTF dei produttori come fonte di giudizio. Fujifilm stessa, in GFX Technologies #3, avverte che le ottiche «can resolve beyond what is on the chart».

La frequenza di Nyquist di un sensore, in lp/mm, e' 1 / (2 × passo dei pixel). Un APS-C Fuji 23,5 × 15,6 mm da 40,2 MP ha un passo di circa 3,02 µm e un Nyquist di circa 166 lp/mm. Nessun obiettivo arriva a contrasto pieno a quella frequenza su tutto il fotogramma; il confronto resta comunque utile per capire quanto e' esigente il sensore.

## I Perceptual Megapixels (P-MPix) di DxOMark

DxOMark misura la nitidezza di una combinazione obiettivo piu' corpo, non dell'ottica da sola. Il punteggio di risoluzione e' espresso in Perceptual Megapixels (P-MPix): un numero che rappresenta i megapixel di un sensore «ideale» che, con ottica perfetta, darebbe la stessa nitidezza percepita. Il valore si ottiene da misure MTF, pesate in modo da tenere conto della percezione visiva, e per gli zoom e' una media sulle focali ([protocollo DxOMark](https://www.dxomark.com/dxomark-lens-camera-sensor-testing-protocol/)).

Limiti importanti, dichiarati da DxOMark o che discendono dal metodo:

- Il P-MPix dipende dal corpo su cui l'ottica e' stata provata. Non si confrontano P-MPix presi su corpi diversi, e non si trasferisce un 28 P-MPix misurato su una fotocamera X a una fotocamera Y di formato o densita' diversi.
- Per la maggior parte delle ottiche, scrive DxOMark, il P-MPix sta tipicamente tra il 50% e il 100% dei pixel del sensore di prova. Differenze sotto 1 P-MPix di solito non si notano.
- E' una misura percepita, in condizioni di laboratorio, non un «numero di megapixel dell'obiettivo».
- Se per una certa combinazione non esiste un test DxOMark verificato, SensorLens non stima un P-MPix al suo posto.

Se in futuro la tabella conterra' un P-MPix verificato, SensorLens lo userà solo a parita' di formato e con megapixel del sensore scelto molto vicini a quelli del corpo di prova. Le soglie «adatto / al limite / non adatto» su quel rapporto (85% e 60%) sono una regola di lettura di SensorLens, non un dato DxOMark. Sono spiegate nel README di questa cartella.

## Densita' di pixel e formato

Due sensori con gli stessi megapixel non sono equivalenti se hanno formato diverso. La grandezza che conta per l'ottica, a parita' di disegno, e' il passo dei pixel (pixel pitch): quanto e' largo un fotosito.

La formula usata da SensorLens, con le dimensioni del sensore del motore di equivalenza, e':

> passo (µm) = radice quadrata di ((larghezza_mm × altezza_mm) / megapixel)

Esempi, con le dimensioni del motore (v9c):

| Formato | Dimensioni (mm) | A 20 MP | A 40 MP | A 61 MP | A 100 MP |
| --- | --- | ---: | ---: | ---: | ---: |
| 1" | 13,2 × 8,8 | 2,41 µm | 1,70 µm | 1,38 µm | 1,08 µm |
| Micro 4/3 | 17,3 × 13 | 3,35 µm | 2,37 µm | 1,92 µm | 1,50 µm |
| APS-C Canon | 22,3 × 14,9 | 4,08 µm | 2,88 µm | 2,33 µm | 1,82 µm |
| APS-C Fuji | 23,5 × 15,6 | 4,28 µm | 3,03 µm | 2,45 µm | 1,91 µm |
| Full frame | 36 × 24 | 6,57 µm | 4,65 µm | 3,76 µm | 2,94 µm |
| Medio formato 44×33 | 43,8 × 32,9 | 8,49 µm | 6,00 µm | 4,86 µm | 3,80 µm |
| Hasselblad 53×40 | 53,4 × 40 | 10,34 µm | 7,31 µm | 5,92 µm | 4,62 µm |

Un APS-C da 40,2 MP (X-T5, X-H2 e successive della stessa generazione) ha un passo di circa 3,02 µm, vicino a quello di un full frame da 61 MP (circa 3,76 µm e' un po' piu' largo; un full frame da circa 95 MP si avvicinerebbe a 3 µm). Per questo un'ottica «da 40 MP su APS-C» e' chiamata a risolvere dettagli molto fini, in termini di lp/mm, piu' di un'ottica su un medio formato da 100 MP, dove i fotositi sono piu' grandi.

Le dichiarazioni dei produttori, quando ci sono, sono sempre legate a un formato e a un numero di pixel precisi. L'elenco ufficiale Fujifilm delle [XF con potere risolvente da 40 MP](https://www.fujifilm-x.com/global/products/cameras/x-h2/) riguarda i 40,2 MP di X-H2 e X-T5, da bordo a bordo alla massima apertura. La [FAQ Fujifilm](https://digitalcamera-support-en.fujifilm.com/digitalcameraengpcdetail?aid=000008292&p=a065i00000975qpAAA&wd=) (aggiornata il 3 settembre 2026) precisa che tutti gli obiettivi X-mount si possono usare su quelle fotocamere, e che anche le ottiche non elencate permettono di sperimentare il miglioramento di risoluzione del sensore da 40 MP. Assenza dall'elenco non significa «non adatto».

## Diaframma e diffrazione

Chiudendo il diaframma si riducono spesso le aberrazioni dell'obiettivo, e l'immagine puo' diventare piu' nitida. Oltre un certo punto succede il contrario: la luce che passa da un'apertura piccola si allarga per diffrazione e forma, sul piano focale, una figura a cerchi concentrici detta disco di Airy. Quando quel disco diventa grande rispetto ai fotositi, i dettagli fini si smorzano, qualunque sia la qualita' dell'ottica e qualunque sia il numero di megapixel ([Cambridge in Colour, Diffraction Limited Photography](https://www.cambridgeincolour.com/tutorials/diffraction-photography.htm)).

Cambridge in Colour descrive la larghezza del disco di Airy come il diametro del primo anello scuro, e ricorda il criterio di Rayleigh: due dischi non sono piu' risolti quando si avvicinano a meno di meta' di quella larghezza. Il diametro del primo anello scuro, in ottica ondulatoria, e':

> d = 2,44 × λ × N

dove λ e' la lunghezza d'onda e N e' il numero f (f/4, f/8, f/11...). Per la luce verde al centro dello spettro visibile si prende di solito λ = 550 nm. A f/16 questa formula da' circa 21,5 µm; il calcolatore di Cambridge in Colour, sulla stessa pagina, indica 21,3 µm, coerente con una λ leggermente diversa (546 nm, riga e del mercurio) o con un arrotondamento.

Una regola di lettura indicativa, non una misura di laboratorio, e' considerare «inizio della diffrazione visibile» il diaframma in cui il diametro di Airy uguaglia due passi di pixel (un criterio vicino al campionamento di Nyquist e al Rayleigh):

> N_indicativo = 2 × p / (2,44 × λ)

Con λ = 550 nm, N_indicativo ≈ 1,49 × p, se p e' il passo in micrometri. Per un APS-C Fuji da 40,2 MP (p ≈ 3,02 µm) si ottiene circa f/4,5. Per un full frame da 24 MP (p ≈ 6,0 µm) si ottiene circa f/8,9. Per un medio formato 44×33 da 102 MP (p ≈ 3,76 µm) si ottiene circa f/5,6.

Questi numeri sono indicativi e gradualissimi: la diffrazione non «si accende» a uno scatto di ghiera. Cambridge in Colour sottolinea che l'effetto e' progressivo, e che prima di limitare la risoluzione puo' gia' ridurre il microcontrasto. Servono anche a ricordare che, su un sensore molto denso, chiudere a f/11 o f/16 ha un costo in nitidezza, indipendente dall'obiettivo.

## Come SensorLens usa queste fonti

Quando scegliete un obiettivo e una risoluzione del sensore, la card «Potere risolvente dell'obiettivo» puo' dire:

- **Adatto**, se una fonte ufficiale raccomanda o dichiara l'ottica per quella classe di sensore (elenco Fujifilm 40 MP su APS-C, dichiarazione di linea GF oltre 100 MP sul medio formato 44×33, dichiarazione Hasselblad a 100 MP, e cosi' via).
- **Non figura nell'elenco ufficiale**, se l'ottica XF e' assente dall'elenco Fujifilm 40 MP. Non e' un «non adatto»: si mostra anche la nota Fujifilm sulle ottiche non elencate.
- **Al limite** o **Non adatto**, solo con un P-MPix DxOMark verificato sulla stessa classe di corpo, e solo come regola di lettura dichiarata.
- **Dato non disponibile**, in tutti gli altri casi, con una spiegazione. Mai una stima al posto del dato.

Esempio verificato: la [FUJINON XF23mmF1.4 R LM WR](https://www.fujifilm-x.com/global/products/cameras/x-h2/) e' nell'elenco ufficiale 40 MP; la precedente XF23mmF1.4 R no. La nuova, su un APS-C da 40,2 MP, risulta «adatta» in base a quella fonte. La precedente risulta «non in elenco ufficiale», non «non adatta».

## Fonti

1. FUJIFILM, [X-H2: XF Lenses Supporting 40MP Resolution](https://www.fujifilm-x.com/global/products/cameras/x-h2/). Elenco ufficiale e nota a pie' di elenco. Consultato il 13 novembre 2026.
2. FUJIFILM, [FAQ: "XF Lenses with 40MP resolving power" Can I use lenses that are not on this list?](https://digitalcamera-support-en.fujifilm.com/digitalcameraengpcdetail?aid=000008292&p=a065i00000975qpAAA&wd=). Aggiornata il 3 settembre 2026 (JST). Consultata il 13 novembre 2026.
3. FUJIFILM, [Changing the game at Photokina 2016](https://www.fujifilm-x.com/global/stories/changing-the-game-at-photokina-2016/). 21 settembre 2016. Dichiarazione di progetto delle GF fino a 100 MP, MTF a 40 e 20 lp/mm.
4. FUJIFILM, [GFX Technologies #3](https://www.fujifilm-x.com/global/stories/gfx-technologies-3/). 7 marzo 2017. «The GF Lenses can cope with a resolution up to 100MP.»
5. FUJIFILM, [GFX 100, pagina speciale](https://www.fujifilm-x.com/en-us/special/gfx100/). «Every lens in the GF lineup has been designed by FUJIFILM to perform at resolutions higher than 100 megapixels.»
6. FUJIFILM, [Masters of Lenses](https://www.fujifilm-x.com/en-gb/special/masters_of_microsite/masters_of_lenses.php). «GF lenses are particularly capable, being able to resolve images to at least 100 megapixels.»
7. FUJIFILM, [GF35-70mmF4.5-5.6 WR](https://www.fujifilm-x.com/global/products/lenses/gf35-70mmf45-56-wr/). «Like all other GF lenses, this compact zoom resolves sensors over 100MP.»
8. DXOMARK, [Lens testing protocol and scores](https://www.dxomark.com/dxomark-lens-camera-sensor-testing-protocol/). Definizione dei P-MPix e limiti. Consultato il 13 novembre 2026.
9. Cambridge in Colour, [Diffraction Limited Photography: Pixel Size, Aperture and Airy Disks](https://www.cambridgeincolour.com/tutorials/diffraction-photography.htm). Disco di Airy, criterio di Rayleigh, rapporto con la dimensione dei pixel. Consultato il 13 novembre 2026.

La tabella versionata, lo schema, la logica dei livelli e i limiti di copertura sono in `README.md` nella stessa cartella.
