# Informe de validació de dades

- **Estat global:** FAIL
- **Fitxer:** `expedients_tributaris_sintetics.csv`
- **Registres parsejats:** 800
- **Columnes:** 40
- **SHA-256:** `75951b6527974f7ec6fee272aaa8e1820c0be8a39cc72b1f62c97fec4ee88a50`
- **Data d'execució (UTC):** 2026-12-11T10:23:04.200721+00:00

## Resum

- Comprovacions executades: 28
- Superades: 20
- Fallides: 1
- No executades: 11
- Errors intencionats corroborats: 684
- Incidències inesperades: 5112
- Possibles coincidències de privacitat: 0

## Comprovacions

| Regla | Estat | Severitat | Registres afectats |
|---|---|---|---:|
| CSV_READ | PASS | INFO | 0 |
| SCHEMA_COLUMNS | PASS | ERROR | 0 |
| DUPLICATE_COLUMNS | PASS | INFO | 0 |
| RECORD_COUNT | PASS | ERROR | 0 |
| CSV_ROW_WIDTH | PASS | INFO | 0 |
| ROW_VALIDATION | PASS | INFO | 0 |
| GT_INPUT_CSV_READ | NOT_EXECUTED | ERROR | 0 |
| ID_UNIQUENESS | PASS | ERROR | 0 |
| RELATED_ID_INTEGRITY | PASS | INFO | 0 |
| REQUIRED_VALUES | PASS | INFO | 0 |
| FIELD_VALUES | PASS | INFO | 0 |
| CATEGORY_DISTRIBUTION | PASS | INFO | 0 |
| ERROR_DECLARATIONS | PASS | INFO | 0 |
| LANGUAGE_DISTRIBUTION | PASS | INFO | 0 |
| TEXT_QUALITY | PASS | INFO | 0 |
| LINGUISTIC_REVIEW | REVIEW_REQUIRED | WARNING | 290 |
| SPURIOUS_CORRELATION_SCREEN | PASS | INFO | 0 |
| QUALITY_LEVELS | NOT_EXECUTED | WARNING | 0 |
| TEMPORAL_COHERENCE | WARNING | WARNING | 64 |
| MONETARY_COHERENCE | WARNING | WARNING | 24 |
| PAYMENT_COMPATIBILITY | NOT_EXECUTED | WARNING | 0 |
| TAX_PROCEDURE_COMPATIBILITY | PASS | INFO | 0 |
| ATTACHMENT_COHERENCE | PASS | INFO | 0 |
| ATTACHMENT_PROCEDURE_COMPATIBILITY | NOT_EXECUTED | WARNING | 0 |
| REPRESENTATION_COHERENCE | WARNING | WARNING | 54 |
| TERRITORIAL_COHERENCE | NOT_EXECUTED | WARNING | 0 |
| COLLECTION_STATE_COHERENCE | NOT_EXECUTED | WARNING | 0 |
| TEMPLATE_GROUPING | PASS | INFO | 800 |
| EXACT_RECORD_DUPLICATES | PASS | INFO | 0 |
| EXACT_TEXT_DUPLICATES | WARNING | WARNING | 248 |
| APPROXIMATE_DUPLICATES | WARNING | WARNING | 4540 |
| ERROR_EVIDENCE | FAIL | ERROR | 996 |
| GROUND_TRUTH | NOT_EXECUTED | ERROR | 0 |
| PRIVACY_SCAN | REVIEW_REQUIRED | WARNING | 0 |
| PARTITION_FILES | NOT_EXECUTED | ERROR | 0 |
| PARTITION_LEAKAGE | NOT_EXECUTED | ERROR | 0 |
| FEATURE_ALLOWLIST | PASS | INFO | 0 |
| ACTUAL_MODEL_FEATURES | NOT_EXECUTED | WARNING | 0 |
| GENERATOR_PROVENANCE | NOT_EXECUTED | WARNING | 0 |

## Limitacions

- Aquesta branca conté CSV buits d'origen, ground truth i particions; no s'han validat 800 expedients.
- El generador i els CSV poblats són en una altra branca i no s'han fusionat ni copiat aquí.
- No hi ha configurat cap catàleg territorial oficial ni cap catàleg de compatibilitat d'adjunts.
- La detecció per patrons no prova l'anonimització ni el compliment del RGPD; cal revisió humana.
- La comparació del ground truth i els controls de particions no es poden executar fins que existeixin aquestes dades.

Les incidències de privacitat es descriuen sense incloure els valors detectats. Un resultat sense coincidències automàtiques no garanteix l'absència de dades personals.
