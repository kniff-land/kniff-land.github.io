# Obiettivo dell'officina (rubrica per il valutatore)

Il lavoro è finito quando TUTTI i criteri sono veri. Ogni criterio si verifica da solo.

1. Esiste /mnt/session/outputs/rapporto.md con: sintomo, causa con almeno un riferimento file:riga, decisione (patch oppure "non è un guasto del programma").
2. Se la decisione è "non è un guasto del programma": il rapporto spiega perché e dà all'ente passi concreti; non esiste patch.diff. In questo caso i criteri da 3 a 10 non si applicano e il repository resta senza modifiche.
3. Esiste /mnt/session/outputs/patch.diff, non vuoto, prodotto da `git diff main` nel repository.
4. La patch aggiunge o modifica almeno un test che riproduce il guasto; il rapporto dice che quel test falliva prima della correzione e passa dopo.
5. `npm test` passa senza test saltati, disattivati o rimossi; il rapporto riporta il numero di test passati.
6. `npx tsc --noEmit` termina senza errori ed `npx eslint` sui file cambiati non segnala errori.
7. La patch non aggiunge chiamate di rete verso servizi diversi da PDND e ANPR, né nuove dipendenze non motivate.
8. La patch e il rapporto non contengono codici fiscali, nomi o altri dati personali, né chiavi o segreti.
9. Il verdetto del Revisore NIS2 è APPROVATA o APPROVATA CON NOTE, ed è riportato nel rapporto.
10. Solo se c'è una patch: CHANGELOG.md ha una voce per la correzione sotto "Non ancora rilasciato".
