# JISA · Fase 9 · Confronto supplementare offline per E9-B

Aggiungi alla Fase 9 un confronto appaiato sull’attribuzione delle chiamate MCP ai task utente. Usa esclusivamente i dati di E9-B raccolti secondo il piano già autorizzato. **Nessun nuovo run, smoke test o replay di rete.** Non riavviare applicazioni, container o modelli. Se la raccolta è ancora in corso, lasciala proseguire invariata e attendi il dataset completo per lo scoring.

## 1. Domanda scientifica

Quando più task concorrenti generano chiamate MCP identiche, quanto si guadagna imponendo un assegnamento globale uno-a-uno? Quanto aggiungono poi i tempi degli scambi con il modello, i contenuti, gli identificativi e le regole specifiche delle applicazioni?

Il confronto con la sola finestra temporale locale non separa questi contributi. TraceWeaver usa anche vincoli di dipendenza e ottimizzazione congiunta probabilistica. La baseline richiesta qui è un confronto interno a vincoli temporali, **non una replica di TraceWeaver**. Non rivendicare superiorità su TraceWeaver o su Pan e Wang.

## 2. Integrità dello studio

- Lavora in una nuova directory `phase9/supplement_offline_attribution/`. Non modificare file congelati, osservatori, manifest, predizioni, ipotesi o metriche primarie. Non intervenire su E9-A o E9-C.
- Prima del calcolo salva piano, codice, test, hash degli input e data. Dichiara quali risultati o etichette avevi già visto. Se il protocollo era congelato, registra l’aggiunta come supplementare successiva al congelamento. Se hai già visto gli esiti, dichiarala anche post hoc. Non sostituire il confronto primario di E9-B.
- Parti dai flussi o dagli eventi osservabili precedenti al matching. Non partire da catene già collegate dal metodo completo. Escludi riferimenti privati, hook, socket del valutatore, seed, piano dei ritardi, ordine dei file, indici dei task e nomi che rivelano la soluzione. Congela le nuove predizioni prima di unirle alle etichette. Non correggere regole dopo lo scoring.
- Usa esclusivamente il campione della Fase 9. I 130/180 della Fase 8 sono un risultato di sviluppo. Non entrano nei nuovi denominatori.

## 3. Metodi da confrontare sulle stesse chiamate

Riusa le predizioni congelate dove coincidono esattamente con una variante. Mantieni anche le analisi già previste da E9-B. Per ciascun metodo specifica gli eventi e i campi ammessi.

| Metodo | Evidenza e regola |
|---|---|
| H · Regola storica | Finestra e argomenti, come in E9-B. |
| L · Tempo locale | Per ciascuna chiamata considera solo i task temporalmente compatibili. Assegna se il candidato è unico. Nessun vincolo fra chiamate. |
| G · Tempo globale | Stessi candidati di L. Imponi congiuntamente una corrispondenza uno-a-uno tra chiamate MCP e task del batch. Nessun dato del modello. |
| T · Tempo globale con modello | Aggiungi a G gli eventi temporali degli scambi col modello. Enumera anche i collegamenti incerti fra eventi. Usa solo ruoli, direzioni e precedenze osservabili, senza contenuti, identificativi di correlazione o regole specifiche dell’app. |
| M · Contenuti e identificativi | Aggiungi a T i soli vincoli generici del metodo completo su contenuti e identificativi. Elenca quali campi partecipano effettivamente. |
| F · Metodo completo | Usa senza modifiche le predizioni dell’algoritmo congelato di E9-B, comprese le regole specifiche dell’applicazione. |

Per L e G usa gli stessi estremi di finestra e la stessa tolleranza temporale già stabiliti in E9-B. Esplicita il trattamento di risposte in streaming, orologi, timestamp uguali e chiusure parziali. Non inventare un ordine fra eventi simultanei. Puoi usare gli ID tecnici per accoppiare richiesta e risposta dello stesso scambio HTTP, mai per collegare scambi diversi nelle varianti temporali.

Per T conserva, dove osservabili, le precedenze tra emissione del modello, invio MCP, risultato del tool, successiva richiesta al modello e fine della risposta al client. Se per riconoscere una fase devi leggere il contenuto o usare un ID, non introdurlo di nascosto. Enumera i ruoli compatibili con i soli tempi oppure dichiara il limite. Se una variante è irrealizzabile, indica NA e spiega quale confronto resta interpretabile.

## 4. Decisione e controlli

Per G, T, M e F verifica la stessa regola conservativa. Considera tutte le ricostruzioni globalmente ammissibili. Per ogni chiamata raccogli i task che le sono assegnati in almeno una soluzione.

- Un solo task possibile e almeno una soluzione globale → assegnazione.
- Più task possibili → ambiguità.
- Nessuna soluzione globale → incoerenza.
- Dati mancanti, assunzione uno-a-uno violata o ricerca incompleta → motivo separato, senza assegnazioni forzate.

Se F adotta regole diverse, preservale e documenta la differenza. Non scegliere il primo candidato, il più vicino o il più probabile. Un batch può contenere sia legami certi sia legami ambigui.

Verifica offline con esempi minimi in memoria che due assegnazioni simmetriche restino ambigue, che un vincolo globale possa risolvere un pareggio locale e che zero soluzioni non produca certezza. Verifica l’invarianza al riordino delle righe a parità di timestamp. Quando aggiungi solo vincoli, controlla che non compaiano nuovi candidati. Dopo aver bloccato le predizioni, controlla nei batch con riferimento completo se la mappatura reale è ancora ammissibile e quale vincolo la esclude per primo.

## 5. Confronti e metriche

Il confronto centrale del supplemento è **F contro T**, in P1 con conversazione condivisa. Riporta anche F contro G. Se T manca, F contro G misura l’apporto combinato degli scambi col modello e delle regole ulteriori. Non attribuirlo ai soli contenuti.

Scomponi il guadagno con G−L, T−G, M−T e F−M. Interpreta ciascuna differenza solo se cambia il singolo gruppo di vincoli indicato. Mostra separatamente conversazioni distinte, P2, applicazione e concorrenza a 2 o 4 task. Riporta anche la sensibilità escludendo i riferimenti deboli, in particolare Flowise.

Usa lo stesso denominatore N di chiamate con riferimento utilizzabile per tutti i metodi. Non eliminare chiamate difficili o batch anomali. Riconcilia task pianificati, chiamate osservate e casi senza riferimento. Per metodo riporta:

- assegnazioni corrette C, errate E e casi non assegnati per motivo;
- corrette sul totale C/N, copertura (C+E)/N e precisione C/(C+E), con NA se il denominatore è zero;
- batch interamente corretti, batch con almeno un errore e batch per cui il riferimento è escluso dai vincoli.

Per confronto riporta differenze appaiate in punti percentuali, chiamate recuperate, corrette perse, nuove false attribuzioni ed errori evitati. Documenta ogni nuova falsa attribuzione. Se calcoli intervalli descrittivi, riusa il piano di E9-B con 10 000 ricampionamenti di batch interi appaiati entro cella e seed fissato. Non trattare le chiamate dello stesso batch come indipendenti.

## 6. Consegna

Produci in inglese una cartella supplementare autonoma, con piano e cronologia, dizionario dei campi, codice, test, hash e un comando offline per rigenerare:

- `method_inputs.csv` con i segnali consentiti e usati per variante;
- `predictions.csv` con una riga per chiamata e metodo, numero di candidati, decisione e motivo;
- `paired_deltas.csv`, `metrics.csv` e `constraint_checks.csv`;
- `SUMMARY.md` con tabella pronta per il paper e una proposta di testo per metodo, risultati e limiti.

Verifica due ricostruzioni pulite senza servizi. Separa chiavi e riferimenti privati dal pacchetto condivisibile. Non aggiornare Overleaf.

Nel riepilogo rispondi anzitutto a questa domanda. **Quanti collegamenti corretti in più otteniamo rispetto a T e, separatamente, a G, e a costo di quante nuove attribuzioni errate?** Se i soli tempi bastano, dillo. Se il guadagno deriva da una sola applicazione o da una sua regola specifica, circoscrivi la conclusione.
