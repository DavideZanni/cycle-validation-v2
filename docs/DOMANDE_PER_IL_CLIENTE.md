# Domande per il cliente

Per il primo incontro con il cliente (lunedì 14-12). Le domande vengono dai dubbi delle
validazioni (prove sulle 14 stampe note e in QA). Il cliente non è tecnico: ogni domanda è
scritta in modo semplice e ha un **esempio** preso da una stampa vera, da mostrare stampata.
Sotto ogni domanda c'è *Perché la chiediamo*: cosa cambia nel programma con la risposta.

Le stampe si riconoscono dal nome che usiamo noi (tra parentesi l'impronta, per trovarle sul PC).
Nel repository niente codici veri: i task sono accorciati (`…230-002`); i codici interi si
leggono dalla stampa.

**Come usarlo:** prima dell'incontro scegli le 10-15 più importanti (segnate con ⭐). Scrivi la
risposta sotto «Risposta:». Dopo l'incontro la portiamo nel programma.

---

## 1. Italiano e inglese

**1.1 ⭐ Quando l'italiano e l'inglese di un'operazione dicono cose diverse, quale delle due
vale?**
Esempio: ciclo DR stadio 7 (`737dec71`), operazione 060. Italiano: «lente con ingrandimento
**superiore** a 4X»; inglese: «magnification **not to exceed** 4X» (non più di 4X). Il DR dice
«not to exceed»: quindi è sbagliato l'italiano.
*Perché la chiediamo:* oggi il programma segnala l'errore ma non dice quale lingua correggere.
Se vale sempre l'inglese (perché viene dal manuale), possiamo scriverlo nel messaggio.
Risposta:

**1.2 ⭐ Una frase che c'è solo in una lingua è un errore?**
Esempi: ciclo A4, operazione 140: in inglese «FPI not required» (FPI non richiesto), in
italiano la frase non c'è. Ciclo A3 stadio 6, operazione 050: una frase c'è solo in italiano.
Ciclo A4, operazioni 020 e 160: lo stesso.
*Perché la chiediamo:* oggi né la v1 né la v2 lo segnalano. Se per voi è un errore, il programma
può dirlo; se è normale (la traduzione può essere più corta), no.
Risposta:

**1.3 La traduzione italiana può riassumere, o deve dire tutto quello che dice l'inglese?**
Esempio: ciclo A1 stadio 7 con errori (`f355dc3c`), operazione 050. Italiano «1) sono ammesse
cricche»; inglese «(1) indications less than 0.015 inch (0.38 mm) are non-interpretable and need
not be evaluated» (le indicazioni sotto 0,38 mm non si valutano).
*Perché la chiediamo:* qui le due frasi dicono cose diverse (e l'italiano è sbagliato). Ma ci
sono casi dove l'italiano è solo più corto: dobbiamo sapere quanto deve essere fedele la
traduzione.
Risposta:

**1.4 Parole diverse con lo stesso significato vanno bene?**
Esempi: «raccordato» contro «blended», «rimosso» contro «removed», «uguali» contro «maintain».
Nel ciclo A3 errori (`e9b74c84`), operazione 040, l'inglese dice «blended» (raccordato) dove
l'italiano dice «rimosso»: lì è un errore. Ma in altri casi i sinonimi sono normali.
*Perché la chiediamo:* per sapere quando una parola diversa è un errore e quando no. Avete un
elenco di parole che devono essere sempre tradotte allo stesso modo?
Risposta:

**1.5 Nei cicli EJ200 le descrizioni sono solo in italiano. Esiste da qualche parte una
versione inglese?**
*Perché la chiediamo:* nei cicli civili il confronto tra le due lingue trova molti errori; negli
EJ200 non si può fare.
Risposta:

---

## 2. Numeri, limiti e conversioni

**2.1 ⭐ Quanto può essere arrotondata una conversione tra pollici e millimetri?**
Esempio: il DR dice «not exceed 0.020 inch», cioè 0,508 mm. Se il ciclo scrive «0,5 mm» è
giusto? E «0,51 mm»? E se scrive «0,6 mm»?
*Perché la chiediamo:* il programma confronta i numeri. Ci serve la tolleranza: arrotondare
sempre verso il valore più sicuro (più piccolo per un massimo)? Al decimo, al centesimo?
Risposta:

**2.2 ⭐ Un ciclo più severo del manuale è giusto o sbagliato?**
Esempio: stadio 5 A1, operazione 030: il ciclo chiede di raccordare a mano circa 0,05 mm più a
fondo dopo la macchina. L'SPM lo chiede per le parti in titanio; la pala è in gamma TiAl, che
l'SPM tratta a parte.
*Perché la chiediamo:* oggi il programma lo segna come «da guardare». Se un ciclo può sempre
chiedere più del manuale, non serve segnalarlo.
Risposta:

**2.3 «Almeno 4» e «più di 4» sono la stessa cosa per voi?**
*Perché la chiediamo:* abbiamo deciso che non è un errore (la differenza è un solo caso). Lo
confermate?
Risposta:

**2.4 La grana 500 va bene quando l'SPM dice «120 grit or finer» (grana 120 o più fine)?**
Esempio: ciclo A3 stadio 6, operazione 025. La v1 dice errore, la v2 dice giusto (500 è più
fine di 120).
*Perché la chiediamo:* è un caso dove v1 e v2 non sono d'accordo.
Risposta:

**2.5 Quando il ciclo chiede all'operatore di scrivere un valore misurato (per esempio «scrivere
la profondità massima dei difetti»), è un limite da controllare?**
Esempio: ciclo DR stadio 7 (`737dec71`), operazione 010.
*Perché la chiediamo:* il programma lo prende per un limite e chiede di guardarlo a mano. Se è
solo una registrazione, possiamo non segnalarlo.
Risposta:

**2.6 Un valore scritto solo in una lingua (per esempio il numero «0.015 inch» solo in inglese)
è un errore?**
Esempio: ciclo A1 stadio 7 con errori (`f355dc3c`), operazione 050, punto 1.
Risposta:

---

## 3. Rimandi tra operazioni

**3.1 ⭐ «Difetti identificati in OP.10» è sbagliato quando la 010 è la nota e
l'identificazione è la 020?**
Esempi: ciclo kaizen, operazione 060; ciclo A4, operazioni 060 e 070. La v1 lo dà come errore
in un caso, la v2 lo segnala come «da guardare».
*Perché la chiediamo:* se è un errore vero lo diciamo come errore; se è un modo di dire comune
(«l'operazione dell'identificazione»), lo togliamo.
Risposta:

**3.2 Un'operazione può rimandare alle operazioni di un altro ciclo?**
Esempio: stadio 5 A1, operazione 010: «identificare i difetti tramite i dettagli tecnici OP.
45-50 del ciclo …» (un ciclo tecnico diverso).
*Perché la chiediamo:* il programma non può controllare un altro ciclo. Possiamo avere accesso a
questi cicli tecnici? Sono documenti che cambiano spesso?
Risposta:

**3.3 «Operazione eventuale»: è giusto non controllare il collaudo che si riferisce a
un'altra operazione?**
Esempio: ciclo A3 errori (`e9b74c84`), operazione 035: «collaudo visivo della rimozione del
metallo in rilievo effettuata in OP.25». Si fa solo se c'è metallo in rilievo (lo dice la 010).
La v1 la dava come errore; la v2 dice «niente da confrontare».
*Perché la chiediamo:* per confermare che questo tipo di collaudo non ha limiti suoi.
Risposta:

**3.4 Lo stesso nei cicli EJ200: «controllo visivo della marcatura eseguita in OP.70» non ha
niente da confrontare con i documenti?**
Esempio: ciclo EJ200 A3, operazione 080.
Risposta:

---

## 4. Manuali, task e revisioni

**4.1 ⭐ Si valida con la revisione del manuale scritta nel ciclo o con l'ultima?**
Esempio: in fondo alla stampa c'è «CHANGE: 41». Se il manuale nel frattempo è cambiato, il ciclo
è sbagliato?
*Perché la chiediamo:* oggi il programma usa l'ultima revisione caricata. Se il ciclo deve
seguire la sua revisione, serve tenere anche le vecchie.
Risposta:

**4.2 ⭐ EJ200: il ciclo cita la issue 01 di un RDR e ne esiste una più recente (02). Il ciclo
va aggiornato o è giusto così?**
Esempio: ciclo EJ200 A3, le fonti.
*Perché la chiediamo:* oggi il programma dà un avviso e controlla con la issue citata. Vogliamo
sapere se deve essere un errore.
Risposta:

**4.3 Un task scritto solo con la sezione (per esempio «70-42-00», senza il numero finale) va
bene?**
Esempio: ciclo DR stadio 7 (`737dec71`), operazione 030.
*Perché la chiediamo:* oggi è un avviso «task incompleto». Se nei cicli DR è normale, lo
togliamo.
Risposta:

**4.4 Quando il ciclo cita un subtask, vuol dire anche i subtask che seguono?**
Esempio: stadio 5 A1, operazione 060: «verificare l'accettabilità secondo subtask …220-001».
Quel subtask parla solo di cricche; i limiti di intaccature e ammaccature sono nei subtask dopo
(…220-002, …220-003).
*Perché la chiediamo:* se citare il primo subtask vuol dire «tutto il paragrafo», il programma
deve leggere anche i successivi.
Risposta:

**4.5 Dopo la rimozione del metallo in rilievo serve sempre l'FPI (liquidi penetranti)?**
Esempio: ciclo A3 stadio 7 (`4e64d49a`): non c'è l'FPI. Il manuale del motore dice che, dopo il
bollettino di servizio, il limite delle intaccature è «accepted through FPI after the removal of
high metal».
*Perché la chiediamo:* se manca l'FPI potrebbe essere un errore che oggi nessuno vede.
Risposta:

**4.6 Nei cicli DR, in fondo alla stampa c'è solo il manuale del motore, senza task. Il
riferimento è soltanto il DR?**
Esempio: ciclo DR stadio 7 con S/N e condition 2. Il DR cita le procedure SPM (raccordatura,
attacco chimico, liquidi penetranti).
*Perché la chiediamo:* per sapere se un ciclo DR va confrontato anche con il manuale del motore,
o solo con il DR. E se volete vedere nella riga del DR i task che il DR cita.
Risposta:

**4.7 Se il DR e il manuale non dicono la stessa cosa, vale sempre il DR?**
Risposta:

**4.8 Quali operazioni non sono mai nei manuali?**
Esempi: presa in carico, prelievo e identificazione, lavaggio, preservazione, collaudo finale con
la checklist. Oggi il programma per queste scrive «niente da confrontare».
*Perché la chiediamo:* per confermare l'elenco e non dare avvisi inutili.
Risposta:

**4.9 Il codice nella riga «SP.ORIG.» deve sempre esistere nell'SPM? Ci sono codici interni che
nei manuali non ci sono?**
Esempio: ciclo A1 stadio 7 con errori, operazione 030 (lì era un errore messo apposta).
Risposta:

**4.10 L'elenco dei P/N ammessi («applicabile solo ai seguenti PN») va controllato con
qualcosa?**
Esempio: ciclo A3 errori (`e9b74c84`), operazione 010.
*Perché la chiediamo:* oggi non lo controlliamo. Se c'è un elenco ufficiale dei P/N per ogni
riparazione, possiamo farlo.
Risposta:

---

## 5. Schede di processo

**5.1 ⭐ La scheda del penetrante per tutto il pezzo con il task del penetrante locale è un
errore?**
Esempio: stadio 5 A1, operazione 050: scheda dell'FPI del pezzo intero con il task dell'FPI
locale (…230-002). Nei 14 cicli noti il task …230-002 va sempre con la scheda locale. La v1 dice
errore, la v2 no.
*Perché la chiediamo:* è un caso dove la v1 forse ha ragione. Se ci confermate la regola la
aggiungiamo.
Risposta:

**5.2 Quali sono i processi speciali che devono sempre avere una scheda?**
Esempi: attacco chimico, liquidi penetranti, sabbiatura, spruzzatura termica (metallizzazione,
plasma), pallinatura. Esiste un elenco ufficiale?
*Perché la chiediamo:* oggi il programma dà l'avviso «scheda mancante» con un elenco suo.
Risposta:

**5.3 Una nota sui tempi tra due operazioni chiede la scheda dell'operazione dopo?**
Esempio: stadio 6 B1, operazione 080 (sabbiatura): «time between grit blast and thermal spray»
(tempo tra sabbiatura e metallizzazione). Abbiamo deciso che la sabbiatura non deve avere la
scheda della metallizzazione. Lo confermate?
Risposta:

**5.4 La lettera della classe dopo lo SP.ORIG. è obbligatoria?**
Esempio: nei 14 cicli l'FPI ha sempre «D», la scheda dell'attacco chimico non ha mai la lettera.
Risposta:

**5.5 ⭐ Dove si trova il documento che dice quale classe di acido usare per ogni materiale?**
*Perché la chiediamo:* manca nella conoscenza, e per questo il programma perde 2 errori noti
(la classe sbagliata nei cicli A1).
Risposta:

**5.6 EJ200: le schede `PG …` vanno controllate? Dove sta il loro elenco con il contenuto?**
*Perché la chiediamo:* oggi negli EJ200 le schede non si controllano.
Risposta:

---

## 6. Macchine (targhe)

**6.1 Una macchina del controllo visivo può fare anche la presa in carico?**
Esempio: stadio 5 A1, operazione 020. La v1 dice errore («serve la targa della presa in
carico»); nei dati quella macchina ha anche la funzione «presa in carico».
Risposta:

**6.2 Chi tiene aggiornato l'elenco delle macchine con le loro funzioni?**
Esempio: in alcuni cicli una targa è attiva ma non ha dati sulle funzioni (avviso «attiva ma
non nei dati delle targhe»).
*Perché la chiediamo:* se l'elenco è incompleto il programma dà avvisi inutili.
Risposta:

**6.3 Il programma deve controllare che la macchina sia adatta all'operazione (per esempio una
macchina di lavaggio per un lavaggio)?**
Risposta:

---

## 7. DR (deroghe)

**7.1 ⭐ Abbiamo capito bene la «condition»?**
Quello che abbiamo capito: la condition è il numero del caso (del difetto) nel DR. Per ogni
pezzo (serial number) il DR dà a ogni condition una decisione: riparare (Repair), accettare così
com'è (Accept as is) o scartare (Reject). È giusto?
Risposta:

**7.2 ⭐ Un ciclo DR deve sempre scrivere il serial number del pezzo?**
Esempio: ciclo DR stadio 7 (`737dec71`): la stampa non ha «S/N» e il DR copre 3 pale, 2 con la
condition 2. Il programma non può sapere quale pala è.
*Perché la chiediamo:* se il serial è obbligatorio, un ciclo senza serial è un errore.
Risposta:

**7.3 Se il DR per lo stesso pezzo dice «riparare» per un difetto e «scartare» per un altro, il
ciclo si può fare?**
*Perché la chiediamo:* oggi, senza la condition, il programma avvisa e controlla le parti da
riparare.
Risposta:

**7.4 Se il DR dice «accettare così com'è» o «scartare», il ciclo di riparazione non dovrebbe
esistere: per voi è un errore del ciclo o un'informazione?**
*Perché la chiediamo:* la v1 lo dava come errore; la v2 lo mostra in azzurro come informazione e
ferma il controllo.
Risposta:

**7.5 Chi usa il programma dove trova serial e condition da scrivere? Sono sempre sulla stampa
(«APPLY ON S/N …»)?**
Risposta:

---

## 8. EJ200

**8.1 ⭐ I codici dopo «SP.ORIG.» nei cicli EJ200 non sono negli RDR. In quale documento sono?**
*Perché la chiediamo:* oggi danno sempre un avviso (0 su 11 trovati negli RDR).
Risposta:

**8.2 Se RDR, RN ed EF non dicono la stessa cosa, quale vale?**
Risposta:

**8.3 Molti RN sono scansioni (immagini). Esistono anche in versione testo?**
*Perché la chiediamo:* le scansioni costano di più da leggere e a volte si leggono male.
Risposta:

**8.4 Quanti cicli EJ200 si scrivono al mese, rispetto ai civili?**
Risposta:

---

## 9. Documenti che mancano

**9.1 ⭐ Dove possiamo trovare questi documenti?** (per ognuno: chi lo ha, dove sta)
- manuali M4, M5, M6; un capitolo di M3; 3 task di M1;
- manuale del motore, pale stadio 6: il REPAIR 001 (sezione 31) e i task …220-265, …220-267,
  …200-268; SPM …340-031 (stadio 6 B1);
- manuale del motore, stadio 5: il testo del subtask …220-001 (ispezione con lente 10X): oggi
  c'è solo il titolo;
- il documento della classe dell'acido (domanda 5.5);
- i DT delle operazioni (domande in `FUNZIONALITA_FUTURE.md` 1.5);
- la checklist del collaudo finale e i dettagli tecnici dell'officina.
Risposta:

**9.2 Chi ci avvisa quando esce un manuale nuovo o una revisione?**
Risposta:

---

## 10. Cosa vi aspettate dal programma

**10.1 ⭐ Cosa è peggio per voi: un errore segnalato che non c'è, o un errore vero non visto?**
*Perché la chiediamo:* da questo dipende quanto essere prudenti. Oggi la v2 ha 0 errori falsi
sulle stampe di prova e dice «da guardare» quando non è sicura.
Risposta:

**10.2 ⭐ Quanti avvisi «da guardare» per ciclo sono accettabili?**
Oggi sono 2-3 per ciclo. Sono troppi?
Risposta:

**10.3 Chi legge il risultato: chi scrive il ciclo, chi lo controlla o chi lo firma? Quando: prima
delle firme o dopo?**
Risposta:

**10.4 Volete che il programma suggerisca la correzione (per esempio il task giusto), o basta
che dica cosa è sbagliato?**
Esempio: nel ciclo A3 errori la v1 suggerisce il task giusto, la v2 dice solo che il task non
esiste.
Risposta:

**10.5 I messaggi in italiano vanno bene? (La v1 scriveva in inglese.)**
Risposta:

**10.6 Un ciclo controllato in uno o due minuti va bene? (Nelle prove la media è sotto il minuto.)**
Risposta:

**10.7 Quali motori e quali pezzi entreranno nel programma? Solo le pale LPT GENX, o anche LEAP
e altri pezzi? Quanti cicli al mese?**
Risposta:

**10.8 Cosa vi ha dato più fastidio della v1? Ci sono errori falsi che vedete spesso?**
Esempi che conosciamo: grana 500, attacco …110-033 «non esiste», targa della presa in carico.
Risposta:

**10.9 Userete il pollice su e giù sotto ogni validazione? Chi guarda quei voti?**
Risposta:

**10.10 I cicli combinati (due riparazioni nello stesso ciclo, per esempio A2 e A4) sono
frequenti?**
Risposta:

---

## 11. Funzionalità future

Le domande sono in `FUNZIONALITA_FUTURE.md`: 1.5 (documenti DT delle operazioni) e 2.6 (cicli
creati da un RDR). Le più importanti:
- dove stanno oggi i DT e chi li cura; se e DT e manuale non sono d'accordo, quale vale;
- chi userebbe la bozza di ciclo creata da un RDR, e in che forma la vuole (Excel, PDF, sistema);
- ci sono cicli già fatti a partire da un RDR, da usare come esempio?
