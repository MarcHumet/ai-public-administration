# Classificació de documents tributaris

Projecte experimental per validar dades sintètiques de procediments tributaris municipals abans de preparar futurs experiments de classificació de documents. Aquesta branca implementa controls de qualitat, coherència, privacitat, ground truth i particions; no neteja dades ni entrena models.

## Validació de dades

El validador carrega els CSV com a cadenes, no modifica els originals i genera informes locals redactats. Les regles i els llindars es configuren a [`configs/validation.yaml`](./configs/validation.yaml). L'arquitectura, el catàleg de controls i les limitacions es descriuen a [`docs/data_validation.md`](./docs/data_validation.md), i l'avaluació de privacitat a [`docs/privacy_assessment.md`](./docs/privacy_assessment.md).

### Dependències i instal·lació

Es requereix Python 3.11 o superior:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -r requirements-test.txt
```

Les dependències d'execució són PyYAML per llegir la configuració i RapidFuzz per cercar similitud textual aproximada. La resta de controls utilitzen la biblioteca estàndard de Python. La validació és local i no envia expedients a serveis externs.

### Execució

Des del directori `01-tax-document-classification/`:

```bash
PYTHONPATH=src python -m tax_classifier.validate_dataset \
  --config configs/validation.yaml
```

Es poden seleccionar les entrades i la destinació dels informes:

```bash
PYTHONPATH=src python -m tax_classifier.validate_dataset \
  --config configs/validation.yaml \
  --dataset data/raw/expedients_tributaris_sintetics.csv \
  --ground-truth data/ground_truth/expedients_ground_truth.csv \
  --report-dir reports \
  --log-level INFO
```

Per executar només l'anàlisi local de privacitat, afegiu `--privacy-only`; per tractar les advertències no bloquejants com a errors, afegiu `--strict`. La CLI també accepta `--help`.

### Informes i interpretació

Cada execució completa escriu:

- `reports/data_quality.json`: estat general, comprovacions, resum i limitacions.
- `reports/data_quality.md`: resum llegible.
- `reports/validation_issues.csv`: incidències sense valors detectats ni fragments sensibles.

Els estats de les comprovacions són `PASS`, `FAIL`, `WARNING`, `NOT_EXECUTED` i `REVIEW_REQUIRED`. Un estat global `INCOMPLETE` indica que falta alguna comprovació obligatòria o una revisió humana. Les anomalies intencionades corroborades es documenten i no provoquen per si soles un error global. Una coincidència de privacitat bloqueja la publicació i retorna el codi 3.

En aquesta branca els CSV de dades i el codi generador són placeholders buits. Per tant, les execucions registren les comprovacions afectades com a no executades/incompletes; no s'afirma que s'hagin validat 800 expedients ni que el dataset estigui acceptat.

### Codis de sortida

| Codi | Significat |
|---:|---|
| 0 | Validació superada, amb o sense advertències no bloquejants. |
| 1 | Errors bloquejants de qualitat. |
| 2 | Error d'execució o de configuració. |
| 3 | Coincidències de privacitat bloquejants. |
| 4 | Validació incompleta per comprovacions obligatòries pendents. |

### Proves

```bash
PYTHONPATH=src python -m pytest tests -q
```

Les proves fan servir fixtures petits i completament artificials. La detecció automàtica és orientativa: l'absència de coincidències no certifica que no hi hagi dades personals, i cal revisar humanament les incidències i la procedència abans de publicar dades.