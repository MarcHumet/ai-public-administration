# Informe de validació de dades

- **Estat global:** FAIL
- **Fitxer:** `expedients_tributaris_sintetics.csv`
- **Registres parsejats:** 800
- **Columnes:** 40
- **SHA-256:** `75951b6527974f7ec6fee272aaa8e1820c0be8a39cc72b1f62c97fec4ee88a50`
- **Data d'execució (UTC):** 2026-12-10T15:28:25.753428+00:00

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

## Conclusions

- **Estructura i contingut: correctes.** S'han validat 800 registres i 40 columnes. Esquema, identificadors únics, valors obligatoris, valors de camp, distribució de categories i d'idiomes, qualitat del text i absència de duplicats exactes de registre han superat les comprovacions.
- **Privacitat:** no hi ha coincidències automàtiques de dades personals (0). Això no garanteix l'anonimització; cal revisió humana.
- **Estat global FAIL, causat per `ERROR_EVIDENCE`** (996 incidències): hi ha 684 errors intencionats corroborats, però les 5.112 incidències inesperades (sobretot `APPROXIMATE_DUPLICATES`, 4.540) indiquen que el generador a partir de plantilles produeix textos massa semblants o errors declarats no evidenciats. Cal revisar-ho abans d'entrenar.
- **Avisos a revisar:**
  - Duplicats de text exactes (248) i aproximats (4.540): risc de sobreajust i de fuita entre particions.
  - Coherència temporal (64), monetària (24) i de representació (54).
  - Revisió lingüística (290 registres), que requereix revisió humana.
- **Controls no executats (11):** ground truth, particions, fuita entre particions, nivells de qualitat, compatibilitat de pagaments i adjunts, coherència territorial i d'estat de cobrament, característiques reals del model i procedència del generador. Falten dades o catàlegs d'entrada; no són fallades del dataset.
- **Conclusió:** el dataset és utilitzable per a exploració, però **no apte per entrenar ni avaluar** fins resoldre `ERROR_EVIDENCE`, reduir duplicats i generar ground truth i particions.

## Propostes de següents passos

1. **Resoldre `ERROR_EVIDENCE`:** revisar `validation_issues.csv`, separar errors declarats sense evidència d'incidències no declarades, i corregir el generador o les declaracions.
2. **Reduir duplicats:** augmentar la variabilitat de plantilles i redactar de nou els textos duplicats; fixar un llindar d'acceptació de similitud.
3. **Corregir incoherències** temporals, monetàries i de representació, o declarar-les com a anomalies intencionades.
4. **Generar el ground truth** (`expedients_ground_truth.csv`) i verificar-lo amb el control `GROUND_TRUTH`.
5. **Crear particions** train/validation/test estratificades i agrupades per plantilla, i executar `PARTITION_LEAKAGE`.
6. **Afegir catàlegs** territorials, d'adjunts i de pagaments, i les metadades de nivell de qualitat, per activar els controls pendents.
7. **Revisió humana** de la revisió lingüística i de privacitat; registrar-ne el resultat a `docs/privacy_assessment.md`.
8. **Tornar a executar la validació** fins a obtenir PASS o avisos acceptats, i després passar al notebook `01_data_exploration` i al preprocessament.

## Limitacions

- Les limitacions següents provenen del text fix de l'informe; la validació d'aquesta execució sí que ha processat 800 expedients.
- El ground truth i les particions encara no existeixen o no s'han validat.
- No hi ha configurat cap catàleg territorial oficial ni cap catàleg de compatibilitat d'adjunts.
- La detecció per patrons no prova l'anonimització ni el compliment del RGPD; cal revisió humana.
- La comparació del ground truth i els controls de particions no es poden executar fins que existeixin aquestes dades.

Les incidències de privacitat es descriuen sense incloure els valors detectats. Un resultat sense coincidències automàtiques no garanteix l'absència de dades personals.
