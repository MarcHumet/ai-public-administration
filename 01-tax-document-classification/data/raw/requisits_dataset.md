# Especificació de requisits del dataset d’expedients tributaris sintètics

**Versió:** 1.0  
**Projecte:** R-19/26-A — Tècnic superior d’informàtica especialitzat en IA, Diputació de Barcelona.  
**Exercici 01:** Classificació automàtica d’expedients tributaris amb Machine Learning i NLP.

## 1. Objectiu i requisits generals

Construir un dataset didàctic realista per practicar classificació multiclasse, qualitat de dades, detecció d’anomalies i automatització administrativa, sense utilitzar expedients personals reals.

| Paràmetre | Requisit |
|---|---|
| Fitxer | `expedients_tributaris_sintetics.csv` |
| Registres | 800 |
| Origen | 100% sintètic |
| Àmbit | Tributs municipals de la província de Barcelona |
| Període simulat | 2023–2026 |
| Format | CSV, UTF-8, separador coma, textos entre cometes quan calgui |
| Idiomes | Català, castellà i mixt |
| Reproductibilitat | Llavor aleatòria fixa i versió del generador documentada |
| Qualitat | Errors, absències i duplicats controlats |
| Dades personals reals | Cap |

## 2. Categories

| Etiqueta | Procediment | Registres |
|---|---|---:|
| DEVOLUCIO | Devolució d’ingressos indeguts | 100 |
| RECURS | Recurs de reposició | 100 |
| FRACCIONAMENT | Ajornament i fraccionament | 100 |
| BONIFICACIO | Bonificacions i exempcions | 100 |
| DOMICILIACIO | Domiciliació bancària | 100 |
| ALLEGACIO | Al·legacions | 100 |
| PRESCRIPCIO | Prescripció de deutes | 100 |
| CERTIFICAT | Certificats tributaris | 100 |

La distribució equilibrada és didàctica, no una estadística de l’ORGT.

## 3. Realisme i fonts de dades

Es poden emprar municipis i codis INE públics, denominacions de tributs, procediments, normativa, terminologia administrativa i formularis públics buits. S’han de generar artificialment identificadors, dates, imports, textos, historial i resolucions. Les dades bancàries s’ometen o se substitueixen per marcadors no operatius.

| Codi | Concepte |
|---|---|
| IBI | Impost sobre béns immobles |
| IVTM | Impost sobre vehicles de tracció mecànica |
| IAE | Impost sobre activitats econòmiques |
| ICIO | Impost sobre construccions, instal·lacions i obres |
| IIVTNU | Impost sobre l’increment de valor dels terrenys de naturalesa urbana |
| TAXA_RESIDUS | Taxa de residus |
| TAXA_GUAL | Taxa de guals |
| TAXA_ALTRES | Altres taxes municipals |
| MULTA_TRANSIT | Sancions de trànsit (ingressos no tributaris) |

Cal limitar les combinacions de tribut i procediment a les administrativament plausibles, excepte anomalies intencionades.

## 4. Diccionari de dades (40 camps)

Els tipus indicats corresponen a la versió neta. La versió amb errors pot contenir valors textuals invàlids. Els imports s’expressen en euros, amb punt decimal en la versió neta; les dates segueixen ISO 8601. Els camps no aplicables es deixen buits.

| Camp | Tipus | Exemple o significat |
|---|---|---|
| id_expedient | String | SYN-2026-000001 |
| id_registre | String | REG-SYN-000001 |
| id_contribuent | String | CONTR-SYN-0001 |
| id_expedient_relacionat | String | SYN-2025-000042 |
| data_presentacio | DateTime | 2026-03-15 10:35:00 |
| municipi | String | Terrassa |
| codi_ine_municipi | String | 08279 |
| exercici_fiscal | Integer | 2025 |
| canal_entrada | Categòric | Seu electrònica |
| tipus_contribuent | Categòric | Persona física |
| tipus_representacio | Categòric | Representant |
| representacio_acreditada | Boolean | True |
| idioma_preferent | Categòric | Català |
| tribut | Categòric | IBI |
| id_rebut | String | REBUT-SYN-00421 |
| import_principal | Float | 425.80 |
| import_recarrec | Float | 42.58 |
| import_interessos | Float | 12.30 |
| import_total | Float | 480.68 |
| import_reclamat | Float | 425.80 |
| estat_pagament | Categòric | Pagat |
| fase_recaptacio | Categòric | Executiva |
| nombre_terminis_sollicitats | Integer | 6 |
| assumpte | String | Rebut cobrat dues vegades |
| exposicio_fets | Text | Descripció dels fets |
| peticio | Text | Sol·licitud del contribuent |
| text_original | Text | Escrit complet rebut |
| idioma_document | Categòric | CA, ES, MIXT |
| nombre_adjunts | Integer | 3 |
| tipus_adjunts | String | Rebut; justificant de pagament |
| origen_document | Categòric | Formulari, PDF, OCR |
| estat_expedient | Categòric | Pendent de revisió |
| unitat_assignada | Categòric | Recaptació |
| data_resolucio | Date | 2026-05-15 |
| resultat_resolucio | Categòric | Estimat parcialment |
| categoria_real | Categòric | DEVOLUCIO |
| categories_secundaries | String | RECURS |
| tipus_error | String | ORTOGRAFIC; OCR |
| nivell_dificultat | Categòric | Alt |
| grup_plantilla | String | TPL-DEV-017 |

**Fuga d’informació:** no utilitzar etiquetes, metadades de generació ni informació posterior a la recepció (unitat assignada, resolució, etc.) com a predictors. Començar amb `text_original` i, opcionalment, `assumpte`.

## 5. Errors i qualitat documental

| Qualitat | Registres | Percentatge |
|---|---:|---:|
| Nets | 360 | 45% |
| Errors lleus | 240 | 30% |
| Errors moderats | 160 | 20% |
| Errors greus | 40 | 5% |

### 5.1. Tipologies i distribució

Els errors poden coexistir. Els percentatges són objectius de disseny, no freqüències oficials.

| Tipus | Percentatge | Registres | Exemple |
|---|---:|---:|---|
| Ortografia | 25% | 200 | `solicito`, `devolucio`, `duplciat` |
| Valors absents | 15% | 120 | Camp buit quan era aplicable |
| OCR | 12% | 96 | `IB1`, `2O26`, `l50,OO`, paraules fragmentades |
| Format | 10% | 80 | `15/03/26`, `1.250,50 EUR` |
| Ambigüitat semàntica | 10% | 80 | Petició indirecta o col·loquial |
| Inconsistències administratives | 8% | 64 | Resolució anterior a la presentació, data impossible |
| Múltiples intencions | 8% | 64 | Recurs i petició subsidiària de fraccionament |
| Assumpte enganyós | 5% | 40 | Títol de recurs però petició de devolució |
| Duplicats o quasi duplicats | 4% | 32 | Mateixa petició amb identificadors de registre diferents |
| Errors aritmètics | 3% | 24 | Total diferent de la suma dels conceptes |

Altres variants: absència d’accents, abreviatures, puntuació irregular, capçaleres repetides, salts de línia incorrectes, municipis mal escrits, codis tributaris erronis i imports negatius incoherents.

### 5.2. Exemples semàntics

- Assumpte «Recurs contra l’IBI», text «He pagat dues vegades el mateix rebut i demano que em retornin els diners»: DEVOLUCIO.
- «No estic d’acord amb la liquidació i, si finalment l’he de pagar, voldria fer-ho en sis mensualitats»: RECURS, amb FRACCIONAMENT secundari.
- «M’han tornat a cobrar això del pis i ja ho vaig pagar fa mesos. Vull que m’ho arreglin»: DEVOLUCIO com a intenció simulada, amb possible revisió humana.
- «No demano que em retornin els diners, sinó pagar a terminis»: FRACCIONAMENT.

La categoria de referència es conserva després de la corrupció. Si el text queda insuficient per inferir-la, s’ha de marcar com a cas difícil i considerar l’abstenció del classificador.

## 6. Diversitat lingüística

| Idioma | Registres | Percentatge |
|---|---:|---:|
| Català | 440 | 55% |
| Castellà | 320 | 40% |
| Mixt | 40 | 5% |

| Registre lingüístic | Registres | Percentatge |
|---|---:|---:|
| Administratiu formal | 240 | 30% |
| Estàndard | 280 | 35% |
| Col·loquial | 200 | 25% |
| Jurídic especialitzat | 80 | 10% |

Distribuir idiomes, registres, longituds i errors entre categories per evitar correlacions espúries.

## 7. Protecció de dades i privacitat

### 7.1. Marc normatiu de referència

- RGPD (UE 2016/679): considerant 26, identificabilitat; article 5, minimització; article 25, privacitat des del disseny.
- Llei orgànica 3/2018 (LOPDGDD).
- Llei 58/2003, general tributària, article 95: caràcter reservat de les dades tributàries.
- Reial decret 311/2022, Esquema Nacional de Seguretat.
- Reglament (UE) 2024/1689, governança i riscos de la IA.

La pseudonimització conserva una possible vinculació amb persones reals; l’anonimització elimina la identificabilitat raonable; la generació sintètica crea registres sense correspondència intencionada amb persones reals. S’escull aquesta última, sense emprar expedients individuals reals com a entrada.

### 7.2. Informació prohibida

| Dada | Alternativa |
|---|---|
| Noms i cognoms | CONTR-SYN-0001 |
| DNI, NIE, passaport | Identificador sintètic no vàlid |
| Adreça particular, coordenades | Municipi |
| Telèfon, correu personal | Ometre |
| IBAN | COMPTE-SYN-0001 |
| Referència cadastral | CAD-SYN-0001 |
| Matrícula | VEH-SYN-0001 |
| Expedient real | EXP-SYN-0001 |
| Informació mèdica, data de naixement exacta | Ometre |

### 7.3. Prevenció de reidentificació

- No copiar casos particulars ni textos d’expedients reals, encara que siguin públics.
- No vincular dades amb padrons, cadastres o bases personals.
- Generar dates, imports i identificadors sense correspondència amb individus reals.
- Evitar circumstàncies biogràfiques singulars i combinacions que reprodueixin casos coneguts.
- No generar identificadors amb formats personals vàlids, ni tan sols ficticis.
- Escanejar tots els camps textuals amb expressions regulars i detectors de PII; revisar manualment els resultats sospitosos.
- Identificar el dataset com a material sintètic, no oficial.

La generació sintètica no constitueix per si sola una garantia jurídica absoluta. Cal validar el resultat i documentar els controls abans de distribuir-lo.

## 8. Regles de coherència administrativa

- Resolució posterior a la presentació.
- Total = principal + recàrrec + interessos.
- Exercici fiscal no posterior a la presentació, segons la simplificació didàctica adoptada.
- Adjunts compatibles amb el procediment.
- Codi INE coherent amb el municipi.
- Expedient pendent sense resolució definitiva.
- Nombre de terminis informat només quan correspon.
- Import reclamat compatible amb els pagaments efectuats.
- Referències a expedients relacionats existents.

Les excepcions introduïdes intencionadament s’han de registrar. Les regles no substitueixen la normativa i les ordenances municipals.

## 9. Particions de Machine Learning

| Partició | Percentatge | Total | Per categoria |
|---|---:|---:|---:|
| Entrenament | 70% | 560 | 70 |
| Validació | 15% | 120 | 15 |
| Test | 15% | 120 | 15 |

Agrupar variants de plantilla, duplicats i expedients relacionats dins de la mateixa partició. Generar estructures textuals de test diferents de les d’entrenament. Ajustar preprocessament i models només amb entrenament; reservar test per a l’avaluació final.

## 10. Exemple de registre

**Versió neta:** «Bon dia, he comprovat que el rebut de l’IBI corresponent a l’exercici 2025 s’ha carregat dues vegades. Adjunto els justificants bancaris i sol·licito la devolució de l’import cobrat indegudament.»

**Versió amb errors:** «Bon dia, e comprovat que el rebut del IB1 corresponent al 2O25 se ma carregat 2 vegades. Adjunto justificants i solicito la devolucio del import cobrat indegudamnt.»

Categoria: DEVOLUCIO. Errors: OCR i ortografia. Identificador: SYN-2026-000127 (fictici).

## 11. Criteris d’acceptació

- [ ] Exactament 800 registres i 100 per categoria.
- [ ] Els 40 camps estan documentats.
- [ ] Identificadors principals únics, fins i tot en duplicats de contingut.
- [ ] Cap expedient personal real utilitzat com a entrada.
- [ ] Cap identificador personal vàlid ni informació personal identificable detectada.
- [ ] Diversitat lingüística i textual suficient.
- [ ] Errors intencionats identificats i diferenciats dels errors del generador.
- [ ] Combinacions tributàries plausibles, excepte anomalies documentades.
- [ ] Etiquetes revisades i duplicats controlats.
- [ ] Sense solapament de grups entre particions.
- [ ] Generació reproduïble.
- [ ] CSV UTF-8 importable amb Pandas.

## 12. Lliurables

| Fitxer | Finalitat |
|---|---|
| expedients_tributaris_sintetics.csv | 800 registres amb errors controlats |
| expedients_ground_truth.csv | Versió neta i etiquetes de referència |
| diccionari_dades.csv | Definició dels 40 camps |
| requisits_dataset.md | Aquesta especificació |
| generar_dataset.py | Generador reproduïble |
| validar_dataset.py | Validacions de qualitat i privacitat |
| informe_qualitat.json | Resultats de les validacions |
| particions.csv | Assignació train/validation/test |
| README.md | Instruccions d’ús |

Les dues versions han de compartir identificadors per poder comparar els valors originals i alterats.

## 13. Exercicis previstos

| Exercici | Tecnologia orientativa |
|---|---|
| Anàlisi exploratòria | Pandas, Matplotlib |
| Valors absents i formats | Pandas, Regex |
| Correcció ortogràfica | NLP |
| Duplicats | RapidFuzz |
| Anomalies | Isolation Forest |
| Classificació textual | TF-IDF, Scikit-learn |
| Classificació semàntica | Sentence Transformers |
| Extracció d’entitats | spaCy |
| Classificació amb LLM | Zero-shot, few-shot |
| Validació | Pydantic, Great Expectations |
| Detecció de PII | Microsoft Presidio |
| Explicabilitat | SHAP |
| Biaixos lingüístics | Mètriques per subgrups |
| Desplegament | FastAPI, Streamlit |
| Monitoratge | MLflow |

## 14. Fonts oficials de referència

- [ORGT](https://orgt.diba.cat/) — procediments i formularis.
- [CIDO](https://cido.diba.cat/) — ordenances fiscals.
- [Idescat](https://www.idescat.cat/) i [INE](https://www.ine.es/) — municipis i codis territorials.
- [Llei general tributària](https://www.boe.es/eli/es/l/2003/12/17/58/con).
- [Llei reguladora de les hisendes locals](https://www.boe.es/eli/es/rdlg/2004/03/05/2/con).
- [Reglament general de recaptació](https://www.boe.es/eli/es/rd/2005/07/29/939/con).
- [Llei 39/2015](https://www.boe.es/eli/es/l/2015/10/01/39/con).
- [RGPD](https://eur-lex.europa.eu/eli/reg/2016/679/oj).
- [LOPDGDD](https://www.boe.es/eli/es/lo/2018/12/05/3/con).
- [APDCAT](https://apdcat.gencat.cat/).
- [ENS](https://www.boe.es/eli/es/rd/2022/05/03/311/con).
- [Reglament europeu d’IA](https://eur-lex.europa.eu/eli/reg/2024/1689/oj).

## 15. Limitacions i decisions de disseny

Les categories, proporcions, errors i camps són propostes didàctiques, no estadístiques internes ni requisits oficials de l’ORGT. Els formularis específics i les combinacions tributàries encara s’han de contrastar abans de generar el dataset. Els controls de privacitat i qualitat són requisits pendents d’execució, no validacions ja superades. Aquest document no inclou encara els 800 registres ni el codi generador.
