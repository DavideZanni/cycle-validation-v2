# Regole dei cartellini operativi (DT)

Cicli EJ200. Aggiornato al 23-12-2026.
**Error** = sbagliato. **Warning** = da guardare a mano. **N/A** = non si applica.

## A. Quando si controllano

1. Il ciclo è di lavaggio se la sua descrizione contiene «CLEANING».
2. Ogni DT si collega all'operazione del ciclo con lo stesso numero.
3. Se la stampa cita il DT ma il file non è caricato: **Warning**.
4. Se l'operazione non cita un DT: **N/A**.
5. Se nel DT non si legge nessuna riga di pezzi: **Warning**.
   - Una riga senza RN né scheda («imbustare il particolare») va bene: valgono solo le regole 6, 7, 8 e 10, e l'OK lo dice.
   - Se la cella della RN è unita, o vuota perché continua dalla riga o dalla pagina sopra, vale la RN di sopra.

## B. Il DT contro il ciclo

6. **Numero del ciclo:** uguale a quello della stampa. Se no: **Error**.
7. **Data:** la data «D.T.» della stampa è uguale alla data del DT. Se no: **Error**.
   - La data del DT è la più recente della tabella «Modifiche», in fondo alla pagina, o quella della revisione.
   - Se non ci sono modifiche né revisioni, vale la data di emissione.
   - Se la data delle modifiche o della revisione non si legge: **Warning**. Se però la stampa ha la data di emissione, va
     bene, e l'OK lo dice.
   - Se la revisione non è successiva all'emissione: **Warning**.
   - Se la stampa non scrive la data, non si confronta.
   - Se la data della stampa è solo nella tabella «Revision» in fondo al DT, resta **Error** e la cella lo dice: la casella
     in alto non è aggiornata.
8. **RN:** ogni RN scritta in «Task» sotto l'operazione è anche nel DT. Se no: **Error**.
   - L'issue non conta.
   - Al contrario, una RN del DT che l'operazione non cita (né in «Task» né nel testo): **Warning**.
   - Se l'operazione non cita nessuna RN in «Task», non si confronta.
   - Se nel DT c'è una RN uguale tranne una cifra, la cella la scrive: di solito è un errore di battitura.
9. **Scheda (PG):** quella di ogni riga del DT è la scheda dell'operazione, o una nominata nel suo testo. Se no: **Error**.
   - Se la riga ha due schede («seguita da», «e a seguire», «è consentito utilizzare»), si confronta la prima.
   - Al contrario, una scheda nominata nel testo dell'operazione che non è in nessuna riga del DT: **Warning**.
   - Se l'operazione non nomina nessuna scheda, non si confronta.
10. **Descrizione:** almeno una parola in comune con quella dell'operazione. Se no: **Warning**.

## C. Ogni riga del DT contro la sua RN

11. **RN:** è tra i documenti ingestionati. Se no: **Warning**. Vale l'issue più recente.
12. **P/N:** ogni P/N della riga è scritto nella RN. Se no: **Error**.
    - Per «Da … A …» nel DT si controllano il primo e l'ultimo.
    - Nella RN vale anche dentro un elenco («G01/G02»), un intervallo («P01 TO P05» ha anche il P03) o spezzato su due righe.
13. **Data module:** è scritto nella RN, sotto «Cleaning Procedure». Se no: **Warning**.
    - Se la cella ne ha più di uno, si controlla il primo (gli altri sono della seconda scheda). Se non ne ha («eseguire sabbiatura …»), non si controlla.
    - La cella dice quale codice scrive il DT e quale la RN.
14. Se la RN rimanda ad altre RN, P/N e data module si cercano anche lì (al massimo 3 passaggi).
15. Se una riga ha due RN e due P/N, si controllano a coppie: il primo con il primo, il secondo con il secondo.
    - Se una riga ha più RN e una non è ingestionata, un P/N o un data module non trovato può essere lì: solo il
      **Warning** della RN che manca (non vale per le coppie).

## D. Il file del data module caricato

16. **Quale:** vale per le righe del DT che scrivono il suo codice (accanto a «DMC:»), anche come secondo della cella. Se nessun DT lo cita: una nota
    sopra la tabella.
17. **Metodo:** se il DT scrive «METODO B», nel file del data module c'è il metodo B. Se no: **Warning**. Se il file non
    scrive nessun metodo, non si confronta (i 5 visti finora non ne scrivono).
18. **Motore e versione:** sono quelli del DT. Se no: **Warning**. Se in uno dei due non si leggono, non si confronta.
19. Se non è caricato: nessun avviso.

## E. Come si scrive il risultato

20. Un solo risultato per operazione, nella colonna «Dettaglio tecnico (DT)». Vale il problema più grave.
21. Lo stesso problema su più righe si scrive una volta sola («Righe 1-28: …»).
22. «ATTENZIONE» e la seconda scheda si scrivono dentro l'OK: non sono un problema.

## F. Che cosa non si controlla

23. Quantità, foto, numeri U.I.N. e S.I.N.
24. Nel data module: passi, tempi e temperature (il ciclo dice solo «come indicato nel D.T.») e il tipo di materiale.

## G. Gli altri controlli

25. Nel ciclo di lavaggio restano attivi gli altri controlli: fonti, task code, targhe e descrizioni.
26. Nei cicli di riparazione si controlla solo l'intestazione dei DT caricati: numero del ciclo, data e descrizione (regole 6, 7 e 10).
