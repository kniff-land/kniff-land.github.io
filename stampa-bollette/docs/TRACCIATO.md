# Tracciato FAT_GPL

Flusso bollette Gas GPL in rete (SIUWEB / STGMII)

Codifica: `cp1252` · ogni bolletta inizia con il record `01001`.
Colonne contate da 1, estremi inclusi. Generato da `config/tracciato_*.yaml` (`python -m bollette documenta`): non modificare a mano.

Legenda certezza: **certo** = verificato sul PDF di riferimento; *probabile* = coerente ma verificato in parte; ⚠ incerto = significato da confermare.

## `01001` testata

Testata documento

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| cod_tipo_servizio | 6 | 7 | testo | *probabile* |  | 03 = gas GPL |
| tipo_bolletta | 8 | 27 | testo | **certo** |  | stampato come 'BOLLETTA <tipo>' |
| riferimento | 28 | 41 | testo | ⚠ incerto |  | /00/0/03/2026/ serie e anno |
| numero | 42 | 49 | testo | **certo** | sì | anonimizzato perche' riconducibile al cliente |
| periodo | 60 | 79 | testo | **certo** |  | es. MAG/LUG 2026 |
| data_emissione | 80 | 89 | data | **certo** |  |  |
| flag_lettura | 90 | 91 | testo | ⚠ incerto |  | LS / LN: non usato in stampa |
| periodo_dal | 92 | 101 | data | **certo** |  |  |
| periodo_al | 102 | 111 | data | **certo** |  |  |

## `01002` testata_2

Codici interni (CI1...)

Certezza: incerto

## `01004` testata_4

Certezza: incerto

## `01005` identificativo

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| id_documento | 6 | 30 | testo | *probabile* |  | TEN_ + servizio + anno + numero |

## `01006` testata_6

Certezza: incerto

## `01007` testata_7

Nota: 0001: progressivo/copia?

Certezza: incerto

## `01008` testata_8

Certezza: incerto

## `02001` codici_cliente

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| cod_anagrafico | 6 | 15 | testo | **certo** | sì |  |
| cod_servizio | 16 | 25 | testo | **certo** | sì |  |

## `02002` intestatario_nome

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| valore | 6 | 45 | testo | **certo** | sì |  |

## `02003` intestatario_indirizzo

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| valore | 6 | 45 | testo | **certo** | sì |  |

## `02004` intestatario_localita

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| valore | 6 | 45 | testo | **certo** | sì | CAP citta' provincia |

## `02005` intestatario_cf

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| valore | 6 | 33 | testo | **certo** | sì |  |

## `02006` intestatario_6

Certezza: incerto

## `02007` intestatario_7

Certezza: incerto

## `02008` intestatario_8

Nota: S/N, significato da confermare

Certezza: incerto

## `03001` recapito_nome

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| valore | 6 | 45 | testo | **certo** | sì |  |

## `03002` recapito_presso

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| valore | 6 | 45 | testo | *probabile* | sì | riga aggiuntiva (c/o) |

## `03003` recapito_indirizzo

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| valore | 6 | 45 | testo | **certo** | sì |  |

## `03004` recapito_localita

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| valore | 6 | 45 | testo | **certo** | sì |  |
| nazione | 46 | 48 | testo | **certo** |  | stampata su riga a parte (es. IT) |

## `04001` fornitura_indirizzo_esteso

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| valore | 6 | 45 | testo | *probabile* | sì |  |

## `04002` fornitura_comune

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| comune | 6 | 35 | testo | *probabile* |  |  |
| istat | 36 | 44 | testo | *probabile* |  |  |
| provincia | 76 | 77 | testo | *probabile* |  |  |

## `04003` fornitura_uso

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| cod_uso | 6 | 9 | testo | *probabile* |  |  |
| uso | 10 | 49 | testo | *probabile* |  | es. DOMESTICO, RISCALDAMENTO INDIVIDUALE |

## `04004` fornitura_4

Certezza: incerto

## `04005` fornitura_servizio

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| cod_servizio | 6 | 15 | testo | **certo** | sì |  |

## `04006` fornitura_6

Certezza: incerto

## `04007` contratto

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| cod_contratto | 6 | 13 | testo | **certo** | sì |  |
| data_inizio | 14 | 23 | data | **certo** |  |  |

## `04008` fornitura_8

Nota: a volte 'C'

Certezza: incerto

## `UC001` ubicazione

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| via | 6 | 39 | testo | **certo** | sì |  |
| civico | 40 | 47 | testo | **certo** | sì |  |
| cod_localita | 48 | 49 | testo | ⚠ incerto |  |  |
| localita | 50 | 89 | testo | **certo** |  |  |

## `UC002` ubicazione_2

Certezza: incerto

## `UC003` ubicazione_3

Certezza: incerto

## `MC001` misuratore

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| modello | 9 | 55 | testo | *probabile* |  | es. CO20 G2.5 A MEMBRANA MID |
| tecnologia | 60 | 104 | testo | *probabile* |  |  |
| tipologia | 109 | 148 | testo | **certo** |  | stampato come 'Tipologia contatore' |

## `06001` ultima_lettura

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| tipo | 6 | 7 | testo | ⚠ incerto |  |  |
| lettura | 8 | 24 | numero | *probabile* |  |  |
| data | 25 | 34 | data | *probabile* |  |  |

## `06002` ultima_lettura_2

Certezza: incerto

## `07001` rec_07

Certezza: incerto

## `DS000` rec_ds

Nota: ripete il codice servizio

Certezza: incerto

## `FE001` rec_fe

Certezza: incerto

## `08001` contatore

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| matricola | 6 | 30 | testo | **certo** | sì |  |
| flag | 45 | 45 | testo | ⚠ incerto |  |  |
| pcs | 61 | 68 | testo | **certo** |  | potere calorifico superiore GJ/Smc |
| data_pcs | 69 | 78 | data | ⚠ incerto |  |  |

## `08002` coefficiente

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| data | 16 | 25 | data | ⚠ incerto |  |  |
| coeff_c | 26 | 35 | testo | **certo** |  | coefficiente di conversione C |

## `08003` punto_riconsegna

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| pdr | 6 | 19 | testo | **certo** | sì |  |
| codice_rete | 66 | 105 | testo | **certo** |  |  |

## `08004` tariffa

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| cod_tariffa | 6 | 12 | testo | ⚠ incerto |  |  |
| descrizione_tariffa | 119 | 158 | testo | *probabile* |  |  |

## `08005` consumo_progressivo

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| prima | 6 | 21 | numero | **certo** |  | consumo anno solare prima della bolletta (Smc) |
| dopo | 22 | 38 | numero | **certo** |  | consumo anno solare dopo la bolletta (Smc) |

## `08006` tariffa_6

Certezza: incerto

## `08007` periodicita

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| periodicita | 8 | 46 | testo | *probabile* |  | es. BIMESTRALI |

## `08008` tariffa_8

Certezza: incerto

## `08009` categoria

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| cod_categoria | 6 | 8 | testo | *probabile* |  |  |
| categoria | 11 | 120 | testo | **certo** |  | Categoria utenza (vuota per i domestici) |

## `08010` tariffa_10

Certezza: incerto

## `09001` consumi

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| data_attuale | 7 | 16 | data | *probabile* |  |  |
| lettura_attuale | 17 | 31 | numero | *probabile* |  |  |
| data_precedente | 33 | 42 | data | *probabile* |  |  |
| lettura_precedente | 43 | 57 | numero | *probabile* |  |  |
| giorni | 58 | 61 | intero | *probabile* |  |  |
| consumo_rilevato | 62 | 77 | numero | **certo** |  | CONSUMI RILEVATI (mc) |
| gia_addebitato | 78 | 93 | numero | *probabile* |  | CONSUMI GIA' ADDEBITATI (mc) |
| smc_fatturati | 182 | 197 | numero | *probabile* |  |  |
| mc_fatturati | 198 | 213 | numero | *probabile* |  |  |

## `09003` consumo_fatturato

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| smc | 6 | 21 | numero | **certo** |  | CONSUMI FATTURATI (Smc) e riquadro CONSUMO MC |

## `29` lettura

Una riga per ogni lettura del periodo (l'ultima e' la 'Ultima Lettura')

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| data | 15 | 24 | data | **certo** |  |  |
| lettura | 25 | 39 | numero | **certo** |  |  |
| consumo_mc | 40 | 54 | numero | *probabile* |  |  |
| coeff_c | 55 | 66 | testo | *probabile* |  |  |
| consumo_smc | 67 | 82 | numero | *probabile* |  |  |
| giorni | 87 | 97 | intero | *probabile* |  |  |
| tipo | 98 | 117 | testo | **certo** |  | Rilevata / Stimata / Autolettura |
| matricola | 118 | 142 | testo | **certo** | sì |  |
| contatore | 143 | 182 | testo | *probabile* |  |  |
| cod_causale | 183 | 185 | testo | *probabile* |  |  |
| causale | 186 | 225 | testo | *probabile* | sì | contiene a volte il nome del letturista |

## `CS` consumo_storico

CS001 = totale anno precedente, CS002-CS013 = consumo per mese (grafico)

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| anno | 8 | 11 | testo | *probabile* |  | solo CS001 |
| dal | 12 | 21 | data | **certo** |  |  |
| al | 22 | 31 | data | **certo** |  |  |
| giorni | 32 | 35 | intero | **certo** |  |  |
| mese | 37 | 38 | testo | **certo** |  |  |
| consumo | 39 | 56 | numero | **certo** |  | valore nel grafico (mc) |
| media_giorno | 57 | 75 | numero | *probabile* |  |  |
| variazione | 76 | 84 | testo | *probabile* |  |  |

## `BC` consumo_annuo

BC001 = consumo annuo (Smc) stampato in 'Consumo annuo'; BC002 = ripartizione mensile

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| valore | 6 | 22 | numero | **certo** |  | solo BC001 |
| mese | 6 | 7 | testo | *probabile* |  | solo BC002 |
| anno | 8 | 11 | testo | *probabile* |  | solo BC002 |
| quota | 12 | 31 | numero | *probabile* |  | solo BC002 |

## `05001` pagamento

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| importo | 6 | 18 | numero | **certo** |  |  |
| scadenza | 20 | 29 | data | **certo** |  |  |
| modalita | 30 | 31 | testo | **certo** |  | BP = addebito in conto (SEPA), AS = azzerata/nulla da pagare, vuoto = bollettino |
| importo_azzerato | 32 | 46 | numero | *probabile* |  |  |
| importo_2 | 47 | 61 | numero | *probabile* |  |  |

## `05002` banca

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| valore | 6 | 85 | testo | **certo** | sì |  |

## `05003` iban

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| valore | 6 | 40 | testo | **certo** | sì |  |

## `SP000` saldo

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| flag | 6 | 6 | testo | ⚠ incerto |  |  |
| importo | 30 | 44 | numero | *probabile* |  |  |

## `SP001` saldo_servizio

Certezza: incerto

## `BQ001` bollo

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| flag | 6 | 9 | testo | ⚠ incerto |  | SBQ quando c'e' bollo di quietanza |

## `UN000` costi_medi

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| costo_medio_bolletta | 16 | 34 | numero | **certo** |  |  |
| imponibile | 35 | 53 | numero | *probabile* |  |  |
| iva | 54 | 72 | numero | *probabile* |  |  |
| smc | 130 | 148 | numero | *probabile* |  |  |
| costo_medio_materia | 168 | 186 | numero | **certo** |  |  |
| spesa_materia | 187 | 205 | numero | *probabile* |  |  |

## `UN001` costi_medi_servizio

Certezza: incerto

## `14` insoluti

14001 PR = fatture precedenti pagate; DI = elenco insoluti (14001..14998), 14999 = totale

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| esito | 6 | 7 | testo | **certo** |  | PR / DI (solo 14001) |
| fattura | 8 | 25 | testo | **certo** |  |  |
| data | 36 | 45 | data | **certo** |  |  |
| importo | 46 | 62 | numero | **certo** |  |  |
| totale | 6 | 22 | numero | **certo** |  | solo 14999 |

## `15000` bollettino_testata

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| cod_anagrafico | 6 | 15 | testo | *probabile* | sì |  |

## `15001` bollettino

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| riferimento | 6 | 32 | testo | ⚠ incerto | sì | codici interni (contiene il numero bolletta) |
| ocr_codice | 34 | 51 | testo | **certo** | sì | codice cliente 18 cifre; 999..9 = nessun bollettino |
| ocr_importo | 53 | 63 | testo | **certo** |  |  |
| ocr_conto | 65 | 76 | testo | **certo** |  |  |
| importo | 88 | 98 | numero | **certo** |  |  |
| scadenza | 100 | 109 | data | **certo** |  |  |

## `NA` note_a

Nota: sempre vuoti nel flusso di esempio

Certezza: incerto

## `16001` rec_16

Certezza: incerto

## `17001` rec_17

Certezza: incerto

## `18` rec_18

Certezza: incerto

## `LY001` layout

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| valore | 6 | 40 | testo | *probabile* |  | nome layout (BOLLETTA_2_0_GAS) |

## `SI` sintesi

Righe di SINTESI DEGLI IMPORTI FATTURATI (pag. 1)

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| livello | 6 | 9 | testo | **certo** |  |  |
| descrizione | 16 | 115 | testo | **certo** |  |  |
| importo | 117 | 134 | numero | **certo** |  |  |

## `SE` sezione

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| livello | 6 | 9 | testo | **certo** |  |  |
| titolo | 10 | 120 | testo | **certo** |  | es. DETTAGLIO PERIODO A CONGUAGLIO |

## `TI` totale_voce (layout `riga_importo`)

Intestazioni/totali di area, voce e raggruppamento

## `NV` riga_valore (layout `riga_importo`)

Righe di dettaglio per fascia/scaglione

## `VA` riga_valore (layout `riga_importo`)

Righe di dettaglio con codice voce

## `AR` arrotondamento (layout `riga_importo`)

## `DO` riga_valore (layout `riga_importo`)

Addebiti diversi (spese di sollecito)

## `DM` mora (layout `riga_importo`)

Interessi di mora (descrizione da col. 21)

## `RM` mora_documento

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| anno | 12 | 15 | testo | **certo** |  |  |
| numero | 17 | 24 | testo | **certo** |  |  |

## `TM` mora_periodo

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| periodo | 12 | 32 | testo | **certo** |  |  |
| tasso | 33 | 38 | testo | **certo** |  |  |
| base | 39 | 63 | numero | **certo** |  |  |
| interessi | 64 | 83 | numero | **certo** |  |  |

## `AA` riga_valore (layout `riga_importo`)

Addebito altre bollette

## `AZ` riga_valore (layout `riga_importo`)

Azzeramento bolletta

## `AI` riga_valore (layout `riga_importo`)

IVA split payment

## `BO` bollo (layout `riga_importo`)

## `IV` iva (layout `riga_importo`)

IV001 = totale IVA (non stampato), IV002+ = una riga per aliquota

## `TS` totale_servizio (layout `riga_importo`)

Nota: riepilogo per aliquota, non stampato

Certezza: probabile

## `TB` totale_bolletta (layout `riga_importo`)

## `TP` totale_pagare (layout `riga_importo`)

## `PA` partita

Nota: riepilogo 'Altre partite' (duplica TI/VA): non stampato

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| periodo | 6 | 26 | testo | *probabile* |  |  |
| codice | 28 | 31 | testo | *probabile* |  |  |
| descrizione | 33 | 84 | testo | *probabile* |  |  |
| importo | 85 | 91 | numero | *probabile* |  |  |

## `DI` iva_riepilogo

| campo | da | a | tipo | certezza | personale | nota |
|---|---|---|---|---|---|---|
| descrizione | 6 | 120 | testo | *probabile* |  |  |
| importo | 190 | 203 | numero | *probabile* |  |  |

## `IM` imposte_copia

Nota: Copia della sezione Imposte con prefisso IM001: non stampata

Certezza: incerto

## Layout condiviso `riga_importo`

| campo | da | a | tipo | certezza | nota |
|---|---|---|---|---|---|
| livello | 6 | 9 | testo | certo | A=area, V=voce, R=raggruppamento, I=iva, T/B/P=totali, X/Z=partite + 3 cifre |
| sottotipo | 10 | 11 | testo | certo | TE=totale esposto in bolletta, TS=totale con ricalcoli (non stampato) |
| periodo | 16 | 36 | testo | certo |  |
| testo | 16 | 115 | testo | certo | descrizione completa (TI, AR, BO, IV ...) |
| codice | 38 | 41 | testo | certo | codice voce tariffaria (VA, DO, AA, AZ, AI) |
| descrizione | 43 | 115 | testo | certo |  |
| descrizione_nv | 38 | 83 | testo | certo | descrizione righe NV (fascia/scaglione) |
| fascia | 84 | 85 | testo | probabile | fascia oraria, sempre F0 (non stampata) |
| tempo | 116 | 126 | testo | certo | es. '31 gg', '-1 mesi' |
| quantita | 127 | 146 | numero | certo |  |
| um_quantita | 148 | 150 | testo | certo |  |
| prezzo | 151 | 170 | testo | certo | prezzo unitario, stampato cosi' com'e' (8 decimali) |
| um_prezzo | 172 | 186 | testo | certo |  |
| importo | 187 | 208 | numero | certo |  |
| iva | 210 | 213 | testo | certo | aliquota o codice: 22, 10, FC=fuori campo, M=mora, B=bollo, EB, ES17 |

## Elenco dei punti incerti da confermare con il fornitore del flusso

- `01001.riferimento` (col. 28-41): /00/0/03/2026/ serie e anno
- `01001.flag_lettura` (col. 90-91): LS / LN: non usato in stampa
- record `01002` (testata_2): significato sconosciuto
- record `01004` (testata_4): significato sconosciuto
- record `01006` (testata_6): significato sconosciuto
- record `01007` (testata_7): 0001: progressivo/copia?
- record `01008` (testata_8): significato sconosciuto
- record `02006` (intestatario_6): significato sconosciuto
- record `02007` (intestatario_7): significato sconosciuto
- record `02008` (intestatario_8): S/N, significato da confermare
- record `04004` (fornitura_4): significato sconosciuto
- record `04006` (fornitura_6): significato sconosciuto
- record `04008` (fornitura_8): a volte 'C'
- `UC001.cod_localita` (col. 48-49): 
- record `UC002` (ubicazione_2): significato sconosciuto
- record `UC003` (ubicazione_3): significato sconosciuto
- `06001.tipo` (col. 6-7): 
- record `06002` (ultima_lettura_2): significato sconosciuto
- record `07001` (rec_07): significato sconosciuto
- record `DS000` (rec_ds): ripete il codice servizio
- record `FE001` (rec_fe): significato sconosciuto
- `08001.flag` (col. 45-45): 
- `08001.data_pcs` (col. 69-78): 
- `08002.data` (col. 16-25): 
- `08004.cod_tariffa` (col. 6-12): 
- record `08006` (tariffa_6): significato sconosciuto
- record `08008` (tariffa_8): significato sconosciuto
- record `08010` (tariffa_10): significato sconosciuto
- `SP000.flag` (col. 6-6): 
- record `SP001` (saldo_servizio): significato sconosciuto
- `BQ001.flag` (col. 6-9): SBQ quando c'e' bollo di quietanza
- record `UN001` (costi_medi_servizio): significato sconosciuto
- `15001.riferimento` (col. 6-32): codici interni (contiene il numero bolletta)
- record `NA` (note_a): sempre vuoti nel flusso di esempio
- record `16001` (rec_16): significato sconosciuto
- record `17001` (rec_17): significato sconosciuto
- record `18` (rec_18): significato sconosciuto
- record `IM` (imposte_copia): Copia della sezione Imposte con prefisso IM001: non stampata
