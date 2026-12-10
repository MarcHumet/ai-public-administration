"""Generate the reproducible, entirely synthetic tax-document dataset.

Generator version: 1.0
Random seed: 20261210
"""

import csv
import random
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path


GENERATOR_VERSION = "1.0"
RANDOM_SEED = 20261210

FIELDS = [
    "id_expedient",
    "id_registre",
    "id_contribuent",
    "id_expedient_relacionat",
    "data_presentacio",
    "municipi",
    "codi_ine_municipi",
    "exercici_fiscal",
    "canal_entrada",
    "tipus_contribuent",
    "tipus_representacio",
    "representacio_acreditada",
    "idioma_preferent",
    "tribut",
    "id_rebut",
    "import_principal",
    "import_recarrec",
    "import_interessos",
    "import_total",
    "import_reclamat",
    "estat_pagament",
    "fase_recaptacio",
    "nombre_terminis_sollicitats",
    "assumpte",
    "exposicio_fets",
    "peticio",
    "text_original",
    "idioma_document",
    "nombre_adjunts",
    "tipus_adjunts",
    "origen_document",
    "estat_expedient",
    "unitat_assignada",
    "data_resolucio",
    "resultat_resolucio",
    "categoria_real",
    "categories_secundaries",
    "tipus_error",
    "nivell_dificultat",
    "grup_plantilla",
]

CATEGORIES = [
    "DEVOLUCIO",
    "RECURS",
    "FRACCIONAMENT",
    "BONIFICACIO",
    "DOMICILIACIO",
    "ALLEGACIO",
    "PRESCRIPCIO",
    "CERTIFICAT",
]

ERROR_QUOTAS = {
    "ORTOGRAFIC": 200,
    "VALORS_ABSENTS": 120,
    "OCR": 96,
    "FORMAT": 80,
    "AMBIGUITAT_SEMANTICA": 80,
    "INCONSISTENCIES_ADMINISTRATIVES": 64,
    "MULTIPLES_INTENCIONS": 64,
    "ASSUMPTE_ENGANYOS": 40,
    "DUPLICATS_QUASI_DUPLICATS": 32,
    "ERRORS_ARITMETICS": 24,
}

MUNICIPALITIES = [
    ("Barcelona", "08019"),
    ("Badalona", "08015"),
    ("Terrassa", "08279"),
    ("Sabadell", "08187"),
    ("Manresa", "08113"),
    ("Mataró", "08121"),
    ("Vic", "08298"),
    ("Granollers", "08096"),
    ("Cornellà de Llobregat", "08073"),
    ("Castelldefels", "08056"),
]

TRIBUTION_BY_CATEGORY = {
    "DEVOLUCIO": ["IBI", "IVTM", "IAE", "ICIO", "IIVTNU", "TAXA_RESIDUS", "TAXA_GUAL", "TAXA_ALTRES", "MULTA_TRANSIT"],
    "RECURS": ["IBI", "IVTM", "IAE", "ICIO", "IIVTNU", "TAXA_RESIDUS", "TAXA_GUAL", "TAXA_ALTRES", "MULTA_TRANSIT"],
    "FRACCIONAMENT": ["IBI", "IVTM", "IAE", "ICIO", "IIVTNU", "TAXA_RESIDUS", "TAXA_GUAL", "TAXA_ALTRES", "MULTA_TRANSIT"],
    "BONIFICACIO": ["IBI", "IVTM", "IAE", "ICIO", "IIVTNU", "TAXA_RESIDUS", "TAXA_GUAL", "TAXA_ALTRES"],
    "DOMICILIACIO": ["IBI", "IVTM", "IAE", "ICIO", "IIVTNU", "TAXA_RESIDUS", "TAXA_GUAL", "TAXA_ALTRES"],
    "ALLEGACIO": ["IBI", "IVTM", "IAE", "ICIO", "IIVTNU", "TAXA_RESIDUS", "TAXA_GUAL", "TAXA_ALTRES", "MULTA_TRANSIT"],
    "PRESCRIPCIO": ["IBI", "IVTM", "IAE", "ICIO", "IIVTNU", "TAXA_RESIDUS", "TAXA_GUAL", "TAXA_ALTRES", "MULTA_TRANSIT"],
    "CERTIFICAT": ["IBI", "IVTM", "IAE", "ICIO", "IIVTNU", "TAXA_RESIDUS", "TAXA_GUAL", "TAXA_ALTRES"],
}

TRIBUT_NAMES = {
    "IBI": "IBI",
    "IVTM": "IVTM",
    "IAE": "IAE",
    "ICIO": "ICIO",
    "IIVTNU": "IIVTNU",
    "TAXA_RESIDUS": "taxa de residus",
    "TAXA_GUAL": "taxa de gual",
    "TAXA_ALTRES": "taxa municipal",
    "MULTA_TRANSIT": "sanció de trànsit",
}

SUBJECTS = {
    "DEVOLUCIO": "Devolució d'ingressos",
    "RECURS": "Recurs de reposició",
    "FRACCIONAMENT": "Sol·licitud de fraccionament",
    "BONIFICACIO": "Sol·licitud de bonificació",
    "DOMICILIACIO": "Domiciliació bancària",
    "ALLEGACIO": "Presentació d'al·legacions",
    "PRESCRIPCIO": "Prescripció de deute",
    "CERTIFICAT": "Certificat tributari",
}

UNITS = {
    "DEVOLUCIO": "Tresoreria",
    "RECURS": "Gestió tributària",
    "FRACCIONAMENT": "Recaptació",
    "BONIFICACIO": "Gestió tributària",
    "DOMICILIACIO": "Recaptació",
    "ALLEGACIO": "Gestió tributària",
    "PRESCRIPCIO": "Recaptació",
    "CERTIFICAT": "Atenció tributària",
}

TEXTS = {
    "DEVOLUCIO": {
        "CA": ("He pagat dues vegades el rebut de {tribut}, exercici {exercici}.", "Demano la devolució de l'import cobrat indegudament."),
        "ES": ("He pagado dos veces el recibo de {tribut}, ejercicio {exercici}.", "Solicito la devolución del importe cobrado indebidamente."),
    },
    "RECURS": {
        "CA": ("No estic d'acord amb la liquidació de {tribut} de l'exercici {exercici}.", "Interposo recurs de reposició i demano que es revisi la liquidació."),
        "ES": ("No estoy de acuerdo con la liquidación de {tribut} del ejercicio {exercici}.", "Interpongo recurso de reposición y solicito que se revise la liquidación."),
    },
    "FRACCIONAMENT": {
        "CA": ("No puc abonar l'import complet de {tribut} de l'exercici {exercici} en un sol pagament.", "Sol·licito l'ajornament i el fraccionament en sis terminis mensuals."),
        "ES": ("No puedo abonar el importe completo de {tribut} del ejercicio {exercici} en un solo pago.", "Solicito el aplazamiento y fraccionamiento en seis plazos mensuales."),
    },
    "BONIFICACIO": {
        "CA": ("Vull que es revisi la bonificació aplicable a {tribut} de l'exercici {exercici}.", "Sol·licito que s'apliqui la bonificació que correspongui."),
        "ES": ("Quiero que se revise la bonificación aplicable a {tribut} del ejercicio {exercici}.", "Solicito que se aplique la bonificación que corresponda."),
    },
    "DOMICILIACIO": {
        "CA": ("Vull canviar la forma de pagament de {tribut} per a l'exercici {exercici}.", "Sol·licito la domiciliació dels pròxims rebuts. Les dades bancàries s'han omès."),
        "ES": ("Quiero cambiar la forma de pago de {tribut} para el ejercicio {exercici}.", "Solicito la domiciliación de los próximos recibos. Los datos bancarios se han omitido."),
    },
    "ALLEGACIO": {
        "CA": ("He rebut una notificació relacionada amb {tribut} de l'exercici {exercici}.", "Presento al·legacions i demano que es valori la documentació aportada."),
        "ES": ("He recibido una notificación relacionada con {tribut} del ejercicio {exercici}.", "Presento alegaciones y solicito que se valore la documentación aportada."),
    },
    "PRESCRIPCIO": {
        "CA": ("El deute de {tribut} que se m'ha notificat correspon a l'exercici {exercici}.", "Sol·licito que es revisi si el deute ha prescrit."),
        "ES": ("La deuda de {tribut} que se me ha notificado corresponde al ejercicio {exercici}.", "Solicito que se revise si la deuda ha prescrito."),
    },
    "CERTIFICAT": {
        "CA": ("Necessito acreditar la meva situació respecte de {tribut} de l'exercici {exercici}.", "Sol·licito l'emissió d'un certificat tributari."),
        "ES": ("Necesito acreditar mi situación respecto a {tribut} del ejercicio {exercici}.", "Solicito la emisión de un certificado tributario."),
    },
}

AMBIGUOUS_TEXTS = {
    "DEVOLUCIO": {
        "CA": "M'han tornat a cobrar això i ja ho vaig pagar fa mesos. Vull que m'ho arreglin.",
        "ES": "Me han vuelto a cobrar eso y ya lo pagué hace meses. Quiero que lo arreglen.",
    },
    "RECURS": {
        "CA": "Aquesta liquidació no em quadra i voldria que algú la tornés a mirar.",
        "ES": "Esta liquidación no me cuadra y quisiera que alguien la revisara otra vez.",
    },
    "FRACCIONAMENT": {
        "CA": "Ara mateix tot de cop em va malament; a veure si ho podem repartir.",
        "ES": "Ahora mismo todo de golpe me viene mal; a ver si se puede repartir.",
    },
    "BONIFICACIO": {
        "CA": "Em sembla que em tocava pagar una mica menys per aquest rebut.",
        "ES": "Creo que me correspondía pagar algo menos por este recibo.",
    },
    "DOMICILIACIO": {
        "CA": "Que els pròxims rebuts es cobrin sols del compte, com els altres.",
        "ES": "Que los próximos recibos se cobren solos de la cuenta, como los otros.",
    },
    "ALLEGACIO": {
        "CA": "No ho veig clar i voldria explicar què ha passat abans que ho tanquin.",
        "ES": "No lo veo claro y quisiera explicar qué ha pasado antes de que lo cierren.",
    },
    "PRESCRIPCIO": {
        "CA": "Això és molt antic; no sé si encara m'ho poden reclamar.",
        "ES": "Esto es muy antiguo; no sé si todavía me lo pueden reclamar.",
    },
    "CERTIFICAT": {
        "CA": "Em cal un paper que digui com tinc aquest tema dels tributs.",
        "ES": "Necesito un documento que diga cómo tengo este asunto de los tributos.",
    },
}

SECONDARY_REQUESTS = {
    "FRACCIONAMENT": {
        "CA": "Si escau, demano també poder pagar l'import en sis terminis.",
        "ES": "Si procede, solicito también poder pagar el importe en seis plazos.",
    },
    "RECURS": {
        "CA": "A més, impugno la liquidació i demano que se'n revisi el càlcul.",
        "ES": "Además, impugno la liquidación y solicito que se revise el cálculo.",
    },
}

INTERNAL_FIELDS = {
    "_errors",
    "_error_capacity",
    "_duplicate",
    "_severity",
    "_language",
    "_register",
    "_tribut",
    "_principal",
    "_total",
}


def _build_text(category, language, register, tribut, fiscal_year):
    fact_templates = TEXTS[category]
    facts = {
        code: fact_templates[code][0].format(tribut=TRIBUT_NAMES[tribut], exercici=fiscal_year)
        for code in ("CA", "ES")
    }
    requests = {code: fact_templates[code][1] for code in ("CA", "ES")}
    if tribut == "MULTA_TRANSIT":
        facts = {
            code: value.replace("sanció de trànsit", "sanció de trànsit (MULTA_TRANSIT)")
            .replace("sanción de tráfico", "sanción de tráfico (MULTA_TRANSIT)")
            for code, value in facts.items()
        }

    if language == "CA":
        fact, request = facts["CA"], requests["CA"]
    elif language == "ES":
        fact, request = facts["ES"], requests["ES"]
    else:
        fact = f"{facts['CA']} {facts['ES']}"
        request = f"{requests['CA']} {requests['ES']}"

    if register == "Col·loquial":
        text = f"Hola, {fact} {request}"
    elif register == "Administratiu formal":
        text = f"EXPOSO/EXPONGO: {fact} Per aquests motius/Por estos motivos, sol·licito/solicito: {request}"
    elif register == "Jurídic especialitzat":
        text = f"FONAMENTS/ANTECEDENTES: {fact} Per tot això/Por todo ello, SOL·LICITO/SOLICITO: {request}"
    else:
        text = f"{fact} {request}"
    return fact, request, text


def _assign_error_types(rows, rng):
    for row in rows:
        if row["_duplicate"]:
            row["_errors"].append("DUPLICATS_QUASI_DUPLICATS")

    remaining_capacity = {
        row["id_expedient"]: row["_error_capacity"] - len(row["_errors"])
        for row in rows
    }
    other_quotas = {
        error: count
        for error, count in ERROR_QUOTAS.items()
        if error != "DUPLICATS_QUASI_DUPLICATS"
    }
    for error, count in sorted(other_quotas.items(), key=lambda item: (-item[1], item[0])):
        eligible = [row for row in rows if remaining_capacity[row["id_expedient"]] > 0]
        eligible.sort(key=lambda row: (-remaining_capacity[row["id_expedient"]], rng.random()))
        if len(eligible) < count:
            raise ValueError(f"No es poden assignar {count} registres a l'error {error}.")
        for row in eligible[:count]:
            row["_errors"].append(error)
            remaining_capacity[row["id_expedient"]] -= 1

    if any(remaining_capacity.values()):
        raise ValueError("La distribució de qualitat no coincideix amb les quotes d'errors.")


def _money(value):
    return f"{value:.2f}"


def _localized_money(value):
    return f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + " EUR"


def _make_record(index, category, language, register, severity, duplicate, rng):
    filing_year = rng.randint(2023, 2026)
    filing_date = date(filing_year, rng.randint(1, 12), 1) + timedelta(days=rng.randint(0, 27))
    filing_time = datetime(
        filing_date.year,
        filing_date.month,
        filing_date.day,
        rng.randint(8, 17),
        rng.choice([0, 15, 30, 45]),
    )
    fiscal_year = rng.randint(max(2023, filing_year - 3), filing_year)
    municipality, ine_code = rng.choice(MUNICIPALITIES)
    tribut = rng.choice(TRIBUTION_BY_CATEGORY[category])

    principal_cents = rng.randint(2500, 250000)
    surcharge_cents = rng.randint(0, principal_cents // 10)
    interest_cents = rng.randint(0, max(1, principal_cents // 100))
    total_cents = principal_cents + surcharge_cents + interest_cents
    principal = principal_cents / 100
    total = total_cents / 100

    fact, request, text = _build_text(category, language, register, tribut, fiscal_year)
    status = rng.choices(["Resolt", "Pendent de revisió"], weights=[7, 3])[0]
    resolution_date = ""
    result = ""
    if status == "Resolt":
        resolution_date = (filing_date + timedelta(days=rng.randint(10, 120))).isoformat()
        result = rng.choice(["Estimat", "Desestimat", "Estimat parcialment"])

    attachment_options = {
        "DEVOLUCIO": ["Rebut; justificant de pagament"],
        "RECURS": ["Liquidació; documentació justificativa"],
        "FRACCIONAMENT": ["Rebut; proposta de terminis"],
        "BONIFICACIO": ["Rebut; documentació acreditativa"],
        "DOMICILIACIO": ["Formulari de domiciliació (compte omès)"],
        "ALLEGACIO": ["Notificació; documentació justificativa"],
        "PRESCRIPCIO": ["Notificació de deute; documentació justificativa"],
        "CERTIFICAT": ["Justificant de sol·licitud"],
    }
    attachment_count = rng.randint(0, 3)
    attachments = rng.choice(attachment_options[category]) if attachment_count else ""
    representation = rng.choice(["Titular", "Representant"])

    return {
        "id_expedient": f"SYN-{filing_year}-{index:06d}",
        "id_registre": f"REG-SYN-{index:06d}",
        "id_contribuent": f"CONTR-SYN-{(index - 1) % 500 + 1:04d}",
        "id_expedient_relacionat": "",
        "data_presentacio": filing_time.strftime("%Y-%m-%d %H:%M:%S"),
        "municipi": municipality,
        "codi_ine_municipi": ine_code,
        "exercici_fiscal": str(fiscal_year),
        "canal_entrada": rng.choice(["Seu electrònica", "Registre presencial", "Correu postal"]),
        "tipus_contribuent": rng.choice(["Persona física", "Persona jurídica"]),
        "tipus_representacio": representation,
        "representacio_acreditada": str(representation == "Representant" and rng.random() < 0.9),
        "idioma_preferent": {"CA": "Català", "ES": "Castellà", "MIXT": "Català"}[language],
        "tribut": tribut,
        "id_rebut": f"REBUT-SYN-{index:06d}",
        "import_principal": _money(principal),
        "import_recarrec": _money(surcharge_cents / 100),
        "import_interessos": _money(interest_cents / 100),
        "import_total": _money(total),
        "import_reclamat": _money(rng.randint(1, principal_cents) / 100),
        "estat_pagament": rng.choice(["Pagat", "Parcialment pagat", "Pendent"]),
        "fase_recaptacio": rng.choice(["Voluntària", "Executiva"]),
        "nombre_terminis_sollicitats": "6" if category == "FRACCIONAMENT" else "",
        "assumpte": SUBJECTS[category],
        "exposicio_fets": fact,
        "peticio": request,
        "text_original": text,
        "idioma_document": language,
        "nombre_adjunts": str(attachment_count),
        "tipus_adjunts": attachments,
        "origen_document": rng.choice(["Formulari", "PDF", "OCR"]),
        "estat_expedient": status,
        "unitat_assignada": UNITS[category],
        "data_resolucio": resolution_date,
        "resultat_resolucio": result,
        "categoria_real": category,
        "categories_secundaries": "",
        "tipus_error": "",
        "nivell_dificultat": "Baix",
        "grup_plantilla": f"TPL-{category[:3]}-{rng.randint(1, 12):03d}",
        "_errors": [],
        "_error_capacity": {"Neta": 0, "Lleu": 1, "Moderada": 2, "Greu": 6}[severity],
        "_duplicate": duplicate,
        "_severity": severity,
        "_language": language,
        "_register": register,
        "_tribut": tribut,
        "_principal": principal,
        "_total": total,
    }


def _apply_errors(rows, rng):
    for row in rows:
        errors = set(row["_errors"])
        if "AMBIGUITAT_SEMANTICA" in errors:
            if row["_language"] == "MIXT":
                row["text_original"] = (
                    AMBIGUOUS_TEXTS[row["categoria_real"]]["CA"]
                    + " "
                    + AMBIGUOUS_TEXTS[row["categoria_real"]]["ES"]
                )
            else:
                row["text_original"] = AMBIGUOUS_TEXTS[row["categoria_real"]][row["_language"]]
            row["exposicio_fets"] = row["text_original"]
            row["peticio"] = ""

        if "MULTIPLES_INTENCIONS" in errors:
            secondary = "RECURS" if row["categoria_real"] == "FRACCIONAMENT" else "FRACCIONAMENT"
            row["categories_secundaries"] = secondary
            language = "ES" if row["_language"] == "ES" else "CA"
            phrase = SECONDARY_REQUESTS[secondary][language]
            if row["_language"] == "MIXT":
                phrase += " " + SECONDARY_REQUESTS[secondary]["ES"]
            row["peticio"] = f"{row['peticio']} {phrase}".strip()
            row["text_original"] = f"{row['text_original']} {phrase}".strip()
            if secondary == "FRACCIONAMENT":
                row["nombre_terminis_sollicitats"] = "6"

        if "ORTOGRAFIC" in errors:
            substitutions = [
                ("documentació", "documentacio"),
                ("devolució", "devolucio"),
                ("sol·licito", "solicito"),
                ("liquidació", "liquidacio"),
                ("bonificació", "bonificacio"),
                ("domiciliació", "domiciliacio"),
                ("prescripció", "prescripcio"),
            ]
            for original, misspelled in substitutions:
                if original in row["text_original"]:
                    row["text_original"] = row["text_original"].replace(original, misspelled, 1)
                    break
            else:
                row["text_original"] += " Documentacio aportada."

        if "OCR" in errors:
            if "IBI" in row["text_original"]:
                row["text_original"] = row["text_original"].replace("IBI", "IB1", 1)
            elif "202" in row["text_original"]:
                row["text_original"] = row["text_original"].replace("202", "2O2", 1)
            else:
                row["text_original"] += " (OCR: l50,OO)"

        if "INCONSISTENCIES_ADMINISTRATIVES" in errors:
            filing_date = datetime.strptime(row["data_presentacio"], "%Y-%m-%d %H:%M:%S").date()
            row["estat_expedient"] = "Resolt"
            row["data_resolucio"] = (filing_date - timedelta(days=rng.randint(1, 30))).isoformat()
            row["resultat_resolucio"] = rng.choice(["Estimat", "Desestimat", "Estimat parcialment"])

        if "ERRORS_ARITMETICS" in errors:
            row["import_total"] = _money(row["_total"] + 1.0)

        missing_field = None
        if "VALORS_ABSENTS" in errors:
            candidates = [
                "id_rebut",
                "import_recarrec",
                "import_interessos",
                "import_reclamat",
                "canal_entrada",
                "tipus_representacio",
                "estat_pagament",
                "fase_recaptacio",
            ]
            if "ERRORS_ARITMETICS" in errors:
                candidates = [
                    "id_rebut",
                    "canal_entrada",
                    "tipus_representacio",
                    "estat_pagament",
                    "fase_recaptacio",
                ]
            missing_field = rng.choice(candidates)
            row[missing_field] = ""

        if "FORMAT" in errors:
            candidates = [
                field
                for field in ("import_principal", "import_recarrec", "import_interessos", "import_reclamat")
                if field != missing_field
            ]
            field = rng.choice(candidates)
            row[field] = _localized_money(float(row[field]))

        if "ASSUMPTE_ENGANYOS" in errors:
            other_category = rng.choice([category for category in CATEGORIES if category != row["categoria_real"]])
            row["assumpte"] = SUBJECTS[other_category]

        if "AMBIGUITAT_SEMANTICA" in errors or len(errors) >= 2:
            row["nivell_dificultat"] = "Alt"
        elif errors:
            row["nivell_dificultat"] = "Mitjà"
        else:
            row["nivell_dificultat"] = rng.choice(["Baix", "Mitjà"])


def _validate(rows):
    if len(rows) != 800:
        raise ValueError(f"S'esperaven 800 registres; se n'han generat {len(rows)}.")
    if len({row["id_expedient"] for row in rows}) != 800:
        raise ValueError("Els identificadors d'expedient no són únics.")
    if len({row["id_registre"] for row in rows}) != 800:
        raise ValueError("Els identificadors de registre no són únics.")
    if any(set(row) - set(FIELDS) - INTERNAL_FIELDS for row in rows):
        raise ValueError("Hi ha camps no previstos a la sortida.")
    if any(set(FIELDS) - set(row) for row in rows):
        raise ValueError("Falta algun dels 40 camps documentats.")

    checks = [
        ("categoria", Counter(row["categoria_real"] for row in rows),
         Counter({category: 100 for category in CATEGORIES})),
        ("idioma", Counter(row["_language"] for row in rows),
         Counter({"CA": 440, "ES": 320, "MIXT": 40})),
        ("registre", Counter(row["_register"] for row in rows),
         Counter({"Administratiu formal": 240, "Estàndard": 280, "Col·loquial": 200, "Jurídic especialitzat": 80})),
        ("errors", Counter(error for row in rows for error in row["_errors"]), Counter(ERROR_QUOTAS)),
        ("qualitat", Counter(row["_severity"] for row in rows),
         Counter({"Neta": 360, "Lleu": 240, "Moderada": 160, "Greu": 40})),
    ]
    for name, actual, expected in checks:
        if actual != expected:
            raise ValueError(f"Distribució de {name} incorrecta: {actual}.")

    for row in rows:
        if len(row["_errors"]) != row["_error_capacity"]:
            raise ValueError(f"Nombre d'errors incoherent a {row['id_expedient']}.")
    for category in CATEGORIES:
        group = [row for row in rows if row["categoria_real"] == category]
        for language, count in (("CA", 55), ("ES", 40), ("MIXT", 5)):
            if sum(row["_language"] == language for row in group) != count:
                raise ValueError(f"Distribució d'idioma incorrecta per {category}.")
        for register, count in (
            ("Administratiu formal", 30),
            ("Estàndard", 35),
            ("Col·loquial", 25),
            ("Jurídic especialitzat", 10),
        ):
            if sum(row["_register"] == register for row in group) != count:
                raise ValueError(f"Distribució de registre incorrecta per {category}.")
    if sum("DUPLICATS_QUASI_DUPLICATS" in row["_errors"] for row in rows) != 32:
        raise ValueError("El nombre de registres duplicats o quasi duplicats no és 32.")


def generate_dataset(output_path=None, seed=RANDOM_SEED):
    rng = random.Random(seed)
    rows = []
    duplicate_pairs = []
    index = 1

    for category in CATEGORIES:
        mild_indices = set(rng.sample(range(100), 30))
        duplicate_indices = set(rng.sample(sorted(mild_indices), 4))
        remaining = set(range(100)) - mild_indices
        moderate_indices = set(rng.sample(sorted(remaining), 20))
        remaining -= moderate_indices
        severe_indices = set(rng.sample(sorted(remaining), 5))

        severities = {
            **{i: "Lleu" for i in mild_indices},
            **{i: "Moderada" for i in moderate_indices},
            **{i: "Greu" for i in severe_indices},
            **{i: "Neta" for i in remaining - severe_indices},
        }

        language_assignments = {i: "CA" for i in duplicate_indices}
        other_indices = [i for i in range(100) if i not in duplicate_indices]
        other_languages = ["CA"] * 51 + ["ES"] * 40 + ["MIXT"] * 5
        rng.shuffle(other_languages)
        language_assignments.update(dict(zip(other_indices, other_languages)))

        register_assignments = {i: "Administratiu formal" for i in duplicate_indices}
        other_registers = (
            ["Administratiu formal"] * 26
            + ["Estàndard"] * 35
            + ["Col·loquial"] * 25
            + ["Jurídic especialitzat"] * 10
        )
        rng.shuffle(other_registers)
        register_assignments.update(dict(zip(other_indices, other_registers)))

        duplicate_group = sorted(duplicate_indices)
        category_offset = len(rows)
        duplicate_pairs.extend([
            (category_offset + duplicate_group[0], category_offset + duplicate_group[1]),
            (category_offset + duplicate_group[2], category_offset + duplicate_group[3]),
        ])

        for local_index in range(100):
            rows.append(
                _make_record(
                    index=index,
                    category=category,
                    language=language_assignments[local_index],
                    register=register_assignments[local_index],
                    severity=severities[local_index],
                    duplicate=local_index in duplicate_indices,
                    rng=rng,
                )
            )
            index += 1

    _assign_error_types(rows, rng)
    _apply_errors(rows, rng)

    for left_index, right_index in duplicate_pairs:
        left, right = rows[left_index], rows[right_index]
        for field in ("assumpte", "exposicio_fets", "peticio", "text_original", "grup_plantilla"):
            right[field] = left[field]

    ids = [row["id_expedient"] for row in rows]
    for row in rows:
        if rng.random() < 0.12:
            row["id_expedient_relacionat"] = rng.choice(
                [item for item in ids if item != row["id_expedient"]]
            )
        row["tipus_error"] = "; ".join(row["_errors"])

    _validate(rows)

    clean_rows = [{field: row[field] for field in FIELDS} for row in rows]
    if output_path is None:
        project_root = Path(__file__).resolve().parents[2]
        output_path = project_root / "data" / "raw" / "expedients_tributaris_sintetics.csv"
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as output_file:
        writer = csv.DictWriter(
            output_file,
            fieldnames=FIELDS,
            quoting=csv.QUOTE_MINIMAL,
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(clean_rows)
    return output_path


if __name__ == "__main__":
    print(generate_dataset())