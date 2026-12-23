# Stato della pulizia (file temporaneo, si toglie alla fine)

- **Partenza:** tag locale `pre-pulizia-2026-12-23` = commit `dc12574`, uguale a `origin/dt` di quel giorno (il push dei tag è
  rifiutato dall'ambiente). `dt` contiene tutto `main` più il lavoro sui cartellini: quindi PR, niente unione a `main`.
- **Prima:** 1880 test circa in 32,5 s (un processo solo), copertura 96%; ruff, format e mypy puliti.
- **Tempi prima (ms):** import servizio 561, `--help` 479, lettura PDF + parser 16, lavaggio completo 74, HTTP 4 × 40 documenti 5821.
- **Rete di sicurezza** (fuori dal repository): 14.494 registrazioni (esiti, payload, letture, messaggi) confrontate dopo ogni modulo.

| Modulo | Righe | Stato |
|---|--:|---|
| tests | 27.000 | in analisi |
| domain, text, config, errors | 1.500 | in analisi |
| ingest, extract, kb, services | 8.100 | in analisi |
| resolve, checks, verdict | 8.400 | in analisi |
| agent, report, pipeline, api, api_utils, app_backend | 7.000 | in analisi |
| evaluation, cli | 8.900 | in analisi |

## Decisioni
- I comandi `eval …` restano tutti: sono funzioni usate dall'utente.
- `sdk_finto/` resta: serve a rifare il pacchetto finto dell'SDK su una copia pulita.
- Non si uniscono le funzioni che si somigliano ma non sono uguali (mutazioni di blind e bench, `_value_below`, `_joined`,
  `parse_yes_no`, elenchi di PDF): cambierebbero i risultati.

## Da fare, dalle analisi (✅ = fatto)
**Bug sicuri (commit a parte, con test):** B1 `repair_notes.chain_from` si ferma con 10+ rimandi · B2 `report/review.py` `_VERDICT`
definito due volte · B3 `secret_check` non segnala `EJ200_VALIDATION_ENABLED=""` · B4 `eval --lista` con BOM.
**kb, ingest, extract, services:** ultima issue pubblicata (2 volte) · `fold_lines`, `page_of`, lettura documenti in `documents.py` ·
`aws_error_code` · `_most` · `Pvrm320Layout` mai passato · `parse_pvrm320_report`, `_page_rows`, `describe_sheet`, `page_grid`, `identify` ·
una sola apertura per pagina PDF · docstring e `__init__`.
**checks, verdict, resolve:** `header_task_codes`, `_dedupe`, `_plain`, regex del task intero, `_all_manuals`, `_correct_description`,
`_supported_description`, `_solved` · `_one`, `told`, `stats["lingue"]`, `extreme_word`, `width` · `check_operations`,
`plan_operation_checks`, `_check_row`, `_decide`, `_diagnose_rows`, `_by_document`, `checked` · letture ripetute in `_written`, `_locations`, `chain_from`.
**agent, report, pipeline, api, app_backend:** `_arun_validation`, `build_legacy_payload`, `feedback_text`, `needed_manuals`,
`review_secret` · `_validate_or_http`, `_query`, `pinned_kb`, `error_response(**extra)` · chiamate bloccanti nel loop (`source_kind`,
`_check_available`) · commenti vecchi.
**evaluation, cli:** `load_report`, `pc_config`, `_line_values`, `_NUMBER`, `op_key`, `_percent`, `_must_exist`, `_is_placeholder`,
`_chosen_sets`, `_s3_store` · `ModelFreeSession.calls`, `KindResult.kind` · `render_summary`, `render_trial`, `export_machines`, `prepare_qa`,
`_run_trial`, `_write_analysis`, `_cycle_differences`, `list_manuals`, `build_variants` · campagna letta tre volte · `git` senza timeout.

## Da scrivere in MIGLIORIE (non si fanno qui)
Timeout di Bedrock nella trascrizione, `redshift-data`, Secrets Manager e CloudWatch · upload letti in RAM prima del turno · attesa tra i
tentativi oltre il tempo massimo · DT e DM scansionati letti uno alla volta · cache senza limite (`_rows`, `_elsewhere`, `_from_text`) ·
`remove_leftovers` toglie le cartelle di un'altra prova in corso · `kb/structured.py` usato solo dai test · issue con lettere ·
`UnicodeDecodeError` e disco pieno non trasformati in un errore chiaro · testo «2 minuti» contro 10 nel riepilogo prove ·
guasto della fonte in `_source_has_text` e `_other_dr`.

## Dubbi

## Prossimo passo
kb, ingest, extract, services; poi i test.
