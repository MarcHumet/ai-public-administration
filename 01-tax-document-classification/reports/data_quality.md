# Informe de validació de dades

- **Estat global:** INCOMPLETE
- **Fitxer:** `expedients_tributaris_sintetics.csv`
- **Registres parsejats:** No disponible
- **Columnes:** No disponible
- **SHA-256:** `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- **Data d'execució (UTC):** 2026-12-10T12:53:25.238700+00:00

## Resum

- Comprovacions executades: 1
- Superades: 1
- Fallides: 0
- No executades: 28
- Errors intencionats corroborats: 0
- Incidències inesperades: 0
- Possibles coincidències de privacitat: 0

## Comprovacions

| Regla | Estat | Severitat | Registres afectats |
|---|---|---|---:|
| CSV_READ | NOT_EXECUTED | ERROR | 0 |
| GT_INPUT_CSV_READ | NOT_EXECUTED | ERROR | 0 |
| ID_UNIQUENESS | NOT_EXECUTED | ERROR | 0 |
| REQUIRED_VALUES | NOT_EXECUTED | ERROR | 0 |
| FIELD_VALUES | NOT_EXECUTED | ERROR | 0 |
| CATEGORY_DISTRIBUTION | NOT_EXECUTED | ERROR | 0 |
| ERROR_DECLARATIONS | NOT_EXECUTED | WARNING | 0 |
| LANGUAGE_DISTRIBUTION | NOT_EXECUTED | WARNING | 0 |
| TEXT_QUALITY | NOT_EXECUTED | WARNING | 0 |
| LINGUISTIC_REVIEW | NOT_EXECUTED | WARNING | 0 |
| QUALITY_LEVELS | NOT_EXECUTED | WARNING | 0 |
| TEMPORAL_COHERENCE | NOT_EXECUTED | WARNING | 0 |
| MONETARY_COHERENCE | NOT_EXECUTED | WARNING | 0 |
| TAX_PROCEDURE_COMPATIBILITY | NOT_EXECUTED | WARNING | 0 |
| ATTACHMENT_COHERENCE | NOT_EXECUTED | WARNING | 0 |
| REPRESENTATION_COHERENCE | NOT_EXECUTED | WARNING | 0 |
| TERRITORIAL_COHERENCE | NOT_EXECUTED | WARNING | 0 |
| PAYMENT_COMPATIBILITY | NOT_EXECUTED | WARNING | 0 |
| COLLECTION_STATE_COHERENCE | NOT_EXECUTED | WARNING | 0 |
| DUPLICATES | NOT_EXECUTED | WARNING | 0 |
| ERROR_EVIDENCE | NOT_EXECUTED | WARNING | 0 |
| GROUND_TRUTH | NOT_EXECUTED | ERROR | 0 |
| PRIVACY_SCAN | NOT_EXECUTED | WARNING | 0 |
| PARTITION_LEAKAGE | NOT_EXECUTED | ERROR | 0 |
| FEATURE_ALLOWLIST | PASS | INFO | 0 |
| ACTUAL_MODEL_FEATURES | NOT_EXECUTED | WARNING | 0 |
| GENERATOR_PROVENANCE | NOT_EXECUTED | WARNING | 0 |
| SCHEMA_COLUMNS | NOT_EXECUTED | ERROR | 0 |
| RECORD_COUNT | NOT_EXECUTED | ERROR | 0 |

## Limitacions

- Aquesta branca conté CSV buits d'origen, ground truth i particions; no s'han validat 800 expedients.
- El generador i els CSV poblats són en una altra branca i no s'han fusionat ni copiat aquí.
- No hi ha configurat cap catàleg territorial oficial ni cap catàleg de compatibilitat d'adjunts.
- La detecció per patrons no prova l'anonimització ni el compliment del RGPD; cal revisió humana.
- La comparació del ground truth i els controls de particions no es poden executar fins que existeixin aquestes dades.

Les incidències de privacitat es descriuen sense incloure els valors detectats. Un resultat sense coincidències automàtiques no garanteix l'absència de dades personals.
