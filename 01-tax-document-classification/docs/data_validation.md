# Validació del conjunt de dades

## Objectiu i abast

El validador comprova la qualitat i la traçabilitat dels CSV sintètics abans d'utilitzar-los en experiments. No modifica les dades, no les neteja ni les imputa, no crea particions i no entrena ni aplica cap model de classificació. Els requisits funcionals de referència continuen sent [`requisits_dataset.md`](./requisits_dataset.md); els paràmetres executables són a [`../configs/validation.yaml`](../configs/validation.yaml).

## Arquitectura i flux

1. La CLI llegeix i valida el YAML de configuració.
2. `structural.py` llegeix cada cel·la com a text, calcula la suma SHA-256 i comprova la capçalera, el nombre de registres, l'amplada de les files i els identificadors.
3. `semantic.py` comprova categories, distribucions declarades, llengua declarada, senyals textuals i evidència mecànica d'alguns errors. Les heurístiques lingüístiques no corregeixen ni reetiqueten expedients.
4. `consistency.py` aplica regles temporals i monetàries amb `Decimal`, i regles didàctiques de compatibilitat. Les comprovacions sense catàleg fiable queden explícitament no executades o pendents de revisió.
5. `duplicates.py` normalitza textos només en memòria per comparar-los, i aplica RapidFuzz quan està instal·lat.
6. `ground_truth.py` compara les versions per `id_expedient`, mai per la posició de les files.
7. `leakage.py` comprova cobertura i distribució dels splits, identificadors, grups de plantilla, textos i expedients relacionats; també comprova la política de predictors.
8. `privacy.py` analitza les cel·les disponibles localment amb patrons i controls de format/dígit de control. Les incidències no contenen els valors coincidents.
9. `reporting.py` escriu l'informe JSON, el resum Markdown i el CSV d'incidències.

## Catàleg resum de regles

| Àmbit | Controls principals |
|---|---|
| Estructura | Lectura UTF-8/CSV, esquema i ordre de les columnes, columnes duplicades, nombre de registres, files malformades, camps obligatoris i formats categòrics/enters. |
| Identificadors | Unicitat de `id_expedient` i resolució de referències a altres expedients. |
| Categories | Taxonomia principal i secundària, categories desconegudes i quotes per categoria. |
| Distribucions | Quotes de llengua i d'errors declarats; les quotes de qualitat no es poden verificar sense metadades independents. |
| Coherència | Dates, període simulat, exercici fiscal, ordre de resolució, imports i sumes, tribut/procediment, representació i adjunts. |
| Errors intencionats | Contrasta les declaracions amb evidència independent quan és determinista; marca ortografia i ambigüitat semàntica per a revisió humana. |
| Duplicats | Files idèntiques, text normalitzat idèntic, similitud aproximada i grups de plantilla. |
| Ground truth | Correspondència un a un, categories i camps alterats permesos segons els tipus d'error declarats. |
| Data leakage | Cobertura completa i única, distribució, identificadors, grups, textos exactes o aproximats i referències relacionades entre splits. |
| Privacitat | Patrons locals per a identificadors, contacte, dades contextuals i alguns dígits de control; inclou els valors de ground truth. |

## Tractament dels errors intencionats

Cada incidència es classifica amb un origen (`EXPECTED_ERROR`, `UNEXPECTED_ERROR` o `UNVERIFIED_ERROR`) i una severitat independent (`INFO`, `WARNING`, `ERROR` o `CRITICAL`). L'etiqueta `tipus_error` no és prova suficient: quan el control pot verificar una alteració, es contrasta amb el contingut; si no pot, el resultat es manté com a pendent de revisió. Les quotes configurades descriuen el que s'espera declarar, no el nombre d'alteracions verificades de manera independent.

Els errors ortogràfics i d'ambigüitat semàntica no es determinen automàticament. Les anomalies administratives declarades poden explicar incoherències temporals comprovables; la resta d'anomalies no declarades continuen sent incidències. No s'utilitza el ground truth per corregir el CSV original.

## Ground truth

La versió neta s'aparella amb la versió alterada exclusivament mitjançant `id_expedient`. Es revisen identificadors absents, duplicats o orfes, divergències de categoria i canvis de camps. Els camps que poden canviar per cada tipus d'error estan enumerats al YAML. Aquesta llista verifica l'abast permès del canvi, però no certifica que el valor net sigui semànticament correcte. Les metadades de control documentades s'exclouen de la comparació substantiva.

## Prevenció de data leakage

Els fitxers `train`, `validation` i `test` es validen només quan existeixen i tenen els camps necessaris. No se'n creen de nous. A més de dimensions i cobertura, es comprova que identificadors, grups de plantilla, textos iguals o molt similars i referències relacionades no travessin particions.

La llista inicial de predictors permesa és `text_original` i, opcionalment, `assumpte`. Les etiquetes, metadades de generació i resultats posteriors a la recepció es consideren prohibitives o no disponibles per al classificador inicial. La política no substitueix la verificació de la configuració real del futur model. Si RapidFuzz falta, la comprovació aproximada queda `NOT_EXECUTED` i la validació obligatòria no es pot considerar completa.

## Coherència administrativa i límits

Les regles de categories tributàries són didàctiques, no obligacions jurídiques. No hi ha un catàleg territorial oficial, versionat i local configurat, ni un catàleg validat d'adjunts per procediment. Tampoc hi ha imports de transaccions que permetin contrastar l'import reclamat amb els pagaments ni historial d'esdeveniments de recaptació. Aquests controls s'informen com a no executats o subjectes a revisió; no s'infereixen resultats.

La similitud textual és lèxica i pot marcar llenguatge administratiu repetit legítim. El valor llindar és configurable. La correlació de Cramér és un filtre exploratori de dependències entre categoria, llengua i errors declarats, no una prova causal ni una anàlisi de biaix.

## Informes i criteris d'acceptació

Cada regla retorna `PASS`, `FAIL`, `WARNING`, `NOT_EXECUTED` o `REVIEW_REQUIRED`. Els estats globals són `PASS`, `PASS_WITH_WARNINGS`, `FAIL` i `INCOMPLETE`. Un error estructural, una fuga de partició o una incidència crítica de privacitat bloqueja l'acceptació. Una comprovació obligatòria no executada o pendent de revisió impedeix un estat global `PASS`. La coincidència de privacitat també bloqueja la publicació.

La validació tècnica no equival a acceptar el dataset: l'acceptació exigeix que totes les comprovacions obligatòries s'hagin executat satisfactòriament i que s'hagin completat les revisions humanes documentades.

## Execució

Des del directori del projecte:

```bash
PYTHONPATH=src python -m tax_classifier.validate_dataset --config configs/validation.yaml
PYTHONPATH=src python -m pytest tests -q
```

Els informes s'escriuen a `reports/data_quality.json`, `reports/data_quality.md` i `reports/validation_issues.csv`. Els codis de sortida de la CLI i les opcions s'expliquen al [README del projecte](../README.md).
