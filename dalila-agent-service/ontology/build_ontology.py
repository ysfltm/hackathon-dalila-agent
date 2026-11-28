"""Build the AFI Dalila OWL 2 / RDF ontology and serialize it to afi_dalila.ttl.

Covers all 9 required concept families:
  Lieu, Lot, SecteurActivite, CommoditeProximite, Demarche,
  Incitation, Organisme, Projet, ServiceAFI
with 8-language rdfs:label & skos:altLabel annotations (including Tunisian Arabizi),
all 8 AFI services (BF22-BF24), and domain reasoning links (BF20).
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, OWL, RDF, RDFS, SKOS, XSD

AFI = Namespace("http://afi.nat.tn/ontology/dalila#")
OUTPUT_PATH = Path(__file__).resolve().parent / "afi_dalila.ttl"

SUPPORTED_LANGS = ("fr", "en", "ar", "ar-TN", "ar-DZ", "ar-LY", "de", "tr")


def _add_labels(
    g: Graph,
    subject: URIRef,
    labels: dict[str, str],
    alt_labels: dict[str, Iterable[str]] | None = None,
) -> None:
    """Attach multilingual rdfs:label and optional skos:altLabel triples."""
    for lang, text in labels.items():
        g.add((subject, RDFS.label, Literal(text, lang=lang)))
    if alt_labels:
        for lang, variants in alt_labels.items():
            for variant in variants:
                g.add((subject, SKOS.altLabel, Literal(variant, lang=lang)))


def _define_schema(g: Graph) -> None:
    """Declare ontology header, 9 concept family classes, and OWL properties."""
    onto_uri = URIRef("http://afi.nat.tn/ontology/dalila")
    g.add((onto_uri, RDF.type, OWL.Ontology))
    g.add((onto_uri, DCTERMS.title, Literal("AFI Dalila Industrial Land Ontology", lang="en")))
    g.add((onto_uri, DCTERMS.title, Literal("Ontologie Foncière Industrielle AFI Dalila", lang="fr")))
    g.add((onto_uri, OWL.versionInfo, Literal("1.0.0")))

    # 9 Core Concept Families
    classes: dict[str, tuple[dict[str, str], dict[str, list[str]]]] = {
        "Lieu": (
            {
                "fr": "Lieu / Zone industrielle",
                "en": "Location / Industrial zone",
                "ar": "موقع / منطقة صناعية",
                "ar-TN": "blasa / manta9a sina3iya",
                "ar-DZ": "blassa / manta9a sina3iya",
                "ar-LY": "makan / mantaqa sina3iya",
                "de": "Standort / Industriegebiet",
                "tr": "Konum / Sanayi bölgesi",
            },
            {
                "fr": ["zone industrielle", "gouvernorat", "délégation", "emplacement"],
                "en": ["industrial zone", "governorate", "location", "site"],
                "ar": ["منطقة صناعية", "ولاية", "موقع"],
                "ar-TN": ["manta9a sina3iya", "zi", "wilaya", "blasa", "9rib"],
                "ar-DZ": ["wilaya", "zone industrielle"],
                "ar-LY": ["mantaqa", "wilaya"],
                "de": ["Gewerbegebiet", "Industriepark"],
                "tr": ["organize sanayi", "bölge"],
            },
        ),
        "Lot": (
            {
                "fr": "Lot / Terrain industriel",
                "en": "Industrial plot / Lot",
                "ar": "مقسم / أرض صناعية",
                "ar-TN": "9at3a / ardh sina3iya",
                "ar-DZ": "9at3a / ard sina3iya",
                "ar-LY": "qit3a / ard sina3iya",
                "de": "Industriegrundstück / Parzelle",
                "tr": "Sanayi arsası / Parsel",
            },
            {
                "fr": ["terrain", "parcelle", "lot industriel", "lotissement"],
                "en": ["plot", "land", "parcel", "industrial lot"],
                "ar": ["أرض", "مقسم صناعي", "قطعة أرض"],
                "ar-TN": ["9at3a", "ardh", "terrain", "lot", "9at3a ardh"],
                "ar-DZ": ["ard", "lot", "9at3a"],
                "ar-LY": ["ard", "qit3a"],
                "de": ["Grundstück", "Gewerbefläche"],
                "tr": ["arsa", "arazi"],
            },
        ),
        "SecteurActivite": (
            {
                "fr": "Secteur d'activité",
                "en": "Business sector",
                "ar": "قطاع النشاط",
                "ar-TN": "9ita3 nachat",
                "ar-DZ": "9ita3 nachat",
                "ar-LY": "qita3 nashat",
                "de": "Wirtschaftszweig / Sektor",
                "tr": "Faaliyet sektörü",
            },
            {
                "fr": ["secteur", "industrie", "activité", "filière"],
                "en": ["sector", "industry", "activity"],
                "ar": ["قطاع", "صناعة", "نشاط"],
                "ar-TN": ["9ita3", "sina3a", "nachat", "secteur"],
                "ar-DZ": ["9ita3", "sina3a"],
                "ar-LY": ["qita3", "sina3a"],
                "de": ["Branche", "Industriezweig"],
                "tr": ["sektör", "sanayi"],
            },
        ),
        "CommoditeProximite": (
            {
                "fr": "Commodité de proximité",
                "en": "Proximity amenity",
                "ar": "مرفق قريب / بنية تحتية",
                "ar-TN": "marfa9 / infrastructure",
                "ar-DZ": "marfa9 / banya ta7tiya",
                "ar-LY": "marfaq / bunya tahtiya",
                "de": "Infrastruktur / Versorgungseinrichtung",
                "tr": "Yakınlık altyapısı / Tesis",
            },
            {
                "fr": ["commodité", "infrastructure", "proximité", "réseau"],
                "en": ["amenity", "utility", "infrastructure", "proximity"],
                "ar": ["بنية تحتية", "مرافق", "شبكة"],
                "ar-TN": ["infrastructure", "marfa9", "daw", "ma", "gaz", "port"],
                "ar-DZ": ["banya", "marafiq"],
                "ar-LY": ["marafiq", "khadamat"],
                "de": ["Infrastruktur", "Anschluss"],
                "tr": ["altyapı", "olanak"],
            },
        ),
        "Demarche": (
            {
                "fr": "Démarche administrative",
                "en": "Administrative procedure",
                "ar": "إجراء إداري",
                "ar-TN": "ijra2 idari / dossier",
                "ar-DZ": "ijra idari",
                "ar-LY": "ijra idari",
                "de": "Verwaltungsverfahren",
                "tr": "İdari işlem / Prosedür",
            },
            {
                "fr": ["démarche", "procédure", "étape", "formalité", "dossier"],
                "en": ["procedure", "step", "process", "formality"],
                "ar": ["إجراءات", "ملف", "مراحل"],
                "ar-TN": ["ijra2at", "dossier", "watha2e9", "mara7el"],
                "ar-DZ": ["ijraat", "dossier"],
                "ar-LY": ["ijraat", "malaf"],
                "de": ["Verfahren", "Antrag"],
                "tr": ["prosedür", "başvuru"],
            },
        ),
        "Incitation": (
            {
                "fr": "Incitation / Subvention",
                "en": "Incentive / Subsidy",
                "ar": "حافز / منحة استثمار",
                "ar-TN": "min7a / tachji3",
                "ar-DZ": "min7a / ta7fiz",
                "ar-LY": "minha / tahfiz",
                "de": "Investitionsanreiz / Subvention",
                "tr": "Yatırım teşviki / Hibe",
            },
            {
                "fr": ["subvention", "incitation", "prime", "exonération", "avantage"],
                "en": ["subsidy", "incentive", "grant", "tax break"],
                "ar": ["منحة", "حوافز", "إعفاء ضريبي"],
                "ar-TN": ["min7a", "prime", "subvention", "tachji3at"],
                "ar-DZ": ["min7a", "ta7fizat"],
                "ar-LY": ["minha", "tahfizat"],
                "de": ["Förderung", "Zuschuss"],
                "tr": ["teşvik", "hibe", "destek"],
            },
        ),
        "Organisme": (
            {
                "fr": "Organisme / Institution",
                "en": "Agency / Institution",
                "ar": "مؤسسة / هيئة عمومية",
                "ar-TN": "mou2assassa / idara",
                "ar-DZ": "mouassassa / hay2a",
                "ar-LY": "muassasa / haya",
                "de": "Behörde / Institution",
                "tr": "Kurum / Ajans",
            },
            {
                "fr": ["organisme", "agence", "administration", "guichet"],
                "en": ["agency", "institution", "authority", "office"],
                "ar": ["وكالة", "مؤسسة", "إدارة"],
                "ar-TN": ["idara", "wakala", "mou2assassa"],
                "ar-DZ": ["wakala", "idara"],
                "ar-LY": ["wakala", "idara"],
                "de": ["Behörde", "Agentur"],
                "tr": ["kurum", "ajans"],
            },
        ),
        "Projet": (
            {
                "fr": "Projet d'investissement",
                "en": "Investment project",
                "ar": "مشروع استثماري",
                "ar-TN": "machrou3 istithmar",
                "ar-DZ": "machrou3 istithmar",
                "ar-LY": "mashru3 istithmar",
                "de": "Investitionsprojekt",
                "tr": "Yatırım projesi",
            },
            {
                "fr": ["projet", "investissement", "usine", "entreprise"],
                "en": ["project", "investment", "factory", "plant"],
                "ar": ["مشروع", "استثمار", "مصنع"],
                "ar-TN": ["machrou3", "ma3mel", "charika", "istithmar"],
                "ar-DZ": ["machrou3", "masna3"],
                "ar-LY": ["mashru3", "masna3"],
                "de": ["Projekt", "Fabrik"],
                "tr": ["proje", "fabrika"],
            },
        ),
        "ServiceAFI": (
            {
                "fr": "Service AFI",
                "en": "AFI Service",
                "ar": "خدمة الوكالة العقارية الصناعية",
                "ar-TN": "khedmet AFI",
                "ar-DZ": "khedmet AFI",
                "ar-LY": "khidmat AFI",
                "de": "AFI-Dienstleistung",
                "tr": "AFI Hizmeti",
            },
            {
                "fr": ["service", "prestation AFI", "attestation", "acte"],
                "en": ["service", "AFI service", "certificate"],
                "ar": ["خدمة", "شهادة", "عقد"],
                "ar-TN": ["khedma", "chahada", "service", "madhmoun"],
                "ar-DZ": ["khedma", "chahada"],
                "ar-LY": ["khidma", "shahada"],
                "de": ["Dienstleistung", "Bescheinigung"],
                "tr": ["hizmet", "belge"],
            },
        ),
    }

    for cls_name, (labels, alt_labels) in classes.items():
        cls_uri = AFI[cls_name]
        g.add((cls_uri, RDF.type, OWL.Class))
        _add_labels(g, cls_uri, labels, alt_labels)

    # Object Properties (Domain Reasoning Links)
    obj_props: list[tuple[str, URIRef, URIRef, str]] = [
        ("requiresOrganisme", AFI.SecteurActivite, AFI.Organisme, "Links a sector to a required partner institution."),
        ("requiresCommodite", AFI.SecteurActivite, AFI.CommoditeProximite, "Links a sector to a required proximity amenity."),
        ("eligibleForIncitation", AFI.SecteurActivite, AFI.Incitation, "Links a sector to eligible investment incentives."),
        ("locatedIn", AFI.Lot, AFI.Lieu, "Links a plot to its industrial zone or location."),
        ("hasCommodite", AFI.Lieu, AFI.CommoditeProximite, "Links a location to available proximity amenities."),
        ("targetsSecteur", AFI.Projet, AFI.SecteurActivite, "Links an investor project to its activity sector."),
        ("usesService", AFI.Projet, AFI.ServiceAFI, "Links a project to an AFI administrative service."),
        ("involvesDemarche", AFI.ServiceAFI, AFI.Demarche, "Links an AFI service to its procedural steps."),
        ("handledByOrganisme", AFI.ServiceAFI, AFI.Organisme, "Links an AFI service to the handling agency."),
    ]
    for prop_name, domain, rng, comment in obj_props:
        prop_uri = AFI[prop_name]
        g.add((prop_uri, RDF.type, OWL.ObjectProperty))
        g.add((prop_uri, RDFS.domain, domain))
        g.add((prop_uri, RDFS.range, rng))
        g.add((prop_uri, RDFS.comment, Literal(comment, lang="en")))

    # Datatype Properties (AFI Service Metadata & MariaDB Bridge)
    data_props: list[tuple[str, URIRef, URIRef]] = [
        ("requiredDocuments", AFI.ServiceAFI, XSD.string),
        ("conditions", AFI.ServiceAFI, XSD.string),
        ("fees", AFI.ServiceAFI, XSD.string),
        ("depositLocation", AFI.ServiceAFI, XSD.string),
        ("sourceUrl", AFI.ServiceAFI, XSD.anyURI),
        ("mariadbTable", OWL.Thing, XSD.string),
        ("mariadbId", OWL.Thing, XSD.string),
        ("governorateCode", AFI.Lieu, XSD.string),
    ]
    for prop_name, domain, rng in data_props:
        prop_uri = AFI[prop_name]
        g.add((prop_uri, RDF.type, OWL.DatatypeProperty))
        g.add((prop_uri, RDFS.domain, domain))
        g.add((prop_uri, RDFS.range, rng))


def _populate_individuals(g: Graph) -> None:
    """Populate individuals across all 9 concept families, 8 services, and domain links."""

    def add_ind(
        name: str,
        cls: URIRef,
        labels: dict[str, str],
        alt_labels: dict[str, list[str]] | None = None,
        extra: list[tuple[URIRef, object]] | None = None,
    ) -> URIRef:
        uri = AFI[name]
        g.add((uri, RDF.type, cls))
        g.add((uri, RDF.type, OWL.NamedIndividual))
        _add_labels(g, uri, labels, alt_labels)
        if extra:
            for pred, obj in extra:
                g.add((uri, pred, obj))
        return uri

    # 1. Organismes
    add_ind(
        "AFI",
        AFI.Organisme,
        {
            "fr": "Agence Foncière Industrielle (AFI)",
            "en": "Industrial Land Agency (AFI)",
            "ar": "الوكالة العقارية الصناعية",
            "ar-TN": "AFI / l'agence foncière industrielle",
            "ar-DZ": "AFI",
            "ar-LY": "AFI",
            "de": "Industriegrundstücksagentur (AFI)",
            "tr": "Sanayi Arazisi Ajansı (AFI)",
        },
        {"fr": ["AFI"], "en": ["AFI"], "ar-TN": ["afi", "wakala"]},
    )
    add_ind(
        "APII",
        AFI.Organisme,
        {
            "fr": "Agence de Promotion de l'Industrie et de l'Innovation (APII)",
            "en": "Agency for the Promotion of Industry and Innovation (APII)",
            "ar": "وكالة النهوض بالصناعة والتجديد",
            "ar-TN": "APII / l'API",
            "ar-DZ": "APII",
            "ar-LY": "APII",
            "de": "Agentur für Industrieförderung und Innovation (APII)",
            "tr": "Sanayi ve İnovasyon Teşvik Ajansı (APII)",
        },
        {"fr": ["APII", "API"], "ar-TN": ["apii", "api"]},
    )
    add_ind(
        "APIA",
        AFI.Organisme,
        {
            "fr": "Agence de Promotion des Investissements Agricoles (APIA)",
            "en": "Agricultural Investment Promotion Agency (APIA)",
            "ar": "وكالة النهوض بالاستثمارات الفلاحية",
            "ar-TN": "APIA / wakalet l'istithmar el file7i",
            "ar-DZ": "APIA",
            "ar-LY": "APIA",
            "de": "Agentur für Agrarinvestitionsförderung (APIA)",
            "tr": "Tarımsal Yatırım Teşvik Ajansı (APIA)",
        },
        {"fr": ["APIA"], "ar-TN": ["apia", "file7a"]},
    )
    add_ind(
        "TIA",
        AFI.Organisme,
        {
            "fr": "Instance Tunisienne de l'Investissement (TIA)",
            "en": "Tunisia Investment Authority (TIA)",
            "ar": "الهيئة التونسية للاستثمار",
            "ar-TN": "TIA",
            "ar-DZ": "TIA",
            "ar-LY": "TIA",
            "de": "Tunesische Investitionsbehörde (TIA)",
            "tr": "Tunus Yatırım Otoritesi (TIA)",
        },
    )
    add_ind(
        "CEPEX",
        AFI.Organisme,
        {
            "fr": "Centre de Promotion des Exportations (CEPEX)",
            "en": "Export Promotion Center (CEPEX)",
            "ar": "مركز النهوض بالصادرات",
            "ar-TN": "CEPEX",
            "ar-DZ": "CEPEX",
            "ar-LY": "CEPEX",
            "de": "Exportförderungszentrum (CEPEX)",
            "tr": "İhracatı Geliştirme Merkezi (CEPEX)",
        },
    )
    add_ind(
        "ONAS",
        AFI.Organisme,
        {
            "fr": "Office National de l'Assainissement (ONAS)",
            "en": "National Sanitation Utility (ONAS)",
            "ar": "الديوان الوطني للتطهير",
            "ar-TN": "ONAS",
            "ar-DZ": "ONAS",
            "ar-LY": "ONAS",
            "de": "Nationales Abwasseramt (ONAS)",
            "tr": "Ulusal Kanalizasyon İdaresi (ONAS)",
        },
    )
    add_ind(
        "ConservationFonciere",
        AFI.Organisme,
        {
            "fr": "Conservation de la Propriété Foncière (CPF)",
            "en": "Land Registry Office (CPF)",
            "ar": "إدارة الملكية العقارية",
            "ar-TN": "el melkiya el 3a9ariya / CPF",
            "ar-DZ": "CPF",
            "ar-LY": "CPF",
            "de": "Grundbuchamt (CPF)",
            "tr": "Tapu Sicil Müdürlüğü (CPF)",
        },
    )

    # 2. Commodites de proximite
    commodities = [
        ("Port", {"fr": "Port maritime", "en": "Seaport", "ar": "ميناء بحري", "ar-TN": "port / mina2", "ar-DZ": "port", "ar-LY": "mina", "de": "Seehafen", "tr": "Deniz limanı"}),
        ("Aeroport", {"fr": "Aéroport", "en": "Airport", "ar": "مطار", "ar-TN": "matar / aéroport", "ar-DZ": "matar", "ar-LY": "matar", "de": "Flughafen", "tr": "Havalimanı"}),
        ("Autoroute", {"fr": "Autoroute", "en": "Highway", "ar": "طريق سيارة", "ar-TN": "autoroute / tri9 sayara", "ar-DZ": "autoroute", "ar-LY": "tariq sari3", "de": "Autobahn", "tr": "Otoyol"}),
        ("Assainissement", {"fr": "Réseau d'assainissement", "en": "Sanitation / Wastewater network", "ar": "شبكة التطهير", "ar-TN": "ONAS / tathir / assainissement", "ar-DZ": "assainissement", "ar-LY": "sarf sihi", "de": "Abwassernetz", "tr": "Kanalizasyon şebekesi"}),
        ("ElectriciteHauteTension", {"fr": "Électricité haute tension", "en": "High-voltage electricity", "ar": "كهرباء الجهد العالي", "ar-TN": "daw haute tension / STEG", "ar-DZ": "kahraba", "ar-LY": "kahraba", "de": "Hochspannungsstrom", "tr": "Yüksek gerilim elektriği"}),
        ("GazNaturel", {"fr": "Gaz naturel", "en": "Natural gas", "ar": "غاز طبيعي", "ar-TN": "gaz tabi3i", "ar-DZ": "gaz", "ar-LY": "gaz", "de": "Erdgas", "tr": "Doğalgaz"}),
        ("FibreOptique", {"fr": "Fibre optique", "en": "Fiber optic network", "ar": "الألياف البصرية", "ar-TN": "fibre optique", "ar-DZ": "fibre", "ar-LY": "alyaf basariya", "de": "Glasfasernetz", "tr": "Fiber optik ağ"}),
    ]
    for name, labels in commodities:
        add_ind(name, AFI.CommoditeProximite, labels, extra=[(AFI.mariadbTable, Literal("zone_services"))])

    # 3. Incitations
    add_ind(
        "Subvention",
        AFI.Incitation,
        {
            "fr": "Subvention d'investissement",
            "en": "Investment subsidy",
            "ar": "منحة استثمار",
            "ar-TN": "min7a / subvention",
            "ar-DZ": "min7a",
            "ar-LY": "minha",
            "de": "Investitionszuschuss",
            "tr": "Yatırım hibesi",
        },
        {"fr": ["subvention", "aide financière"], "ar-TN": ["min7a", "flous", "mousa3ada"]},
    )
    add_ind(
        "PrimeInvestissement",
        AFI.Incitation,
        {
            "fr": "Prime d'investissement",
            "en": "Investment bonus",
            "ar": "منحة الاستثمار",
            "ar-TN": "prime d'investissement / min7a",
            "ar-DZ": "prime",
            "ar-LY": "minha",
            "de": "Investitionsprämie",
            "tr": "Yatırım primi",
        },
    )
    add_ind(
        "PrimeDeveloppementRegional",
        AFI.Incitation,
        {
            "fr": "Prime de développement régional",
            "en": "Regional development grant",
            "ar": "منحة التنمية الجهوية",
            "ar-TN": "min7et tanmiya jihawiya",
            "ar-DZ": "tanmiya jihawiya",
            "ar-LY": "tanmiya jihawiya",
            "de": "Regionalförderung",
            "tr": "Bölgesel kalkınma teşviki",
        },
    )
    add_ind(
        "ExonerationFiscale",
        AFI.Incitation,
        {
            "fr": "Exonération fiscale",
            "en": "Tax exemption",
            "ar": "إعفاء جبائي",
            "ar-TN": "i3fa2 jiba2i / bla9ch dariba",
            "ar-DZ": "i3fa daribi",
            "ar-LY": "i3fa daribi",
            "de": "Steuerbefreiung",
            "tr": "Vergi muafiyeti",
        },
    )

    # 4. Secteurs d'activite + Domain Reasoning Links (BF20)
    sectors = [
        (
            "Peche",
            {
                "fr": "Pêche et aquaculture",
                "en": "Fisheries and aquaculture",
                "ar": "الصيد البحري وتربية الأحياء المائية",
                "ar-TN": "sayd ba7ri / 7out",
                "ar-DZ": "sayd bahri",
                "ar-LY": "sayd bahri",
                "de": "Fischerei und Aquakultur",
                "tr": "Balıkçılık ve su ürünleri",
            },
            {"fr": ["pêche", "aquaculture"], "ar-TN": ["7out", "sayd", "peche"]},
            [
                (AFI.requiresOrganisme, AFI.APIA),
                (AFI.requiresCommodite, AFI.Port),
                (AFI.requiresCommodite, AFI.Assainissement),
                (AFI.eligibleForIncitation, AFI.PrimeInvestissement),
                (AFI.eligibleForIncitation, AFI.Subvention),
            ],
        ),
        (
            "Agroalimentaire",
            {
                "fr": "Industrie agroalimentaire",
                "en": "Agri-food industry",
                "ar": "الصناعات الغذائية",
                "ar-TN": "sina3at ghidha2iya / agroalimentaire",
                "ar-DZ": "sina3at ghidaiya",
                "ar-LY": "sina3at ghidaiya",
                "de": "Agrar- und Lebensmittelindustrie",
                "tr": "Tarım ve gıda sanayi",
            },
            {"fr": ["agroalimentaire", "alimentaire"], "ar-TN": ["agro", "mekla", "ghidha2iya"]},
            [
                (AFI.requiresOrganisme, AFI.APIA),
                (AFI.requiresOrganisme, AFI.APII),
                (AFI.requiresOrganisme, AFI.ONAS),
                (AFI.requiresCommodite, AFI.Assainissement),
                (AFI.requiresCommodite, AFI.ElectriciteHauteTension),
                (AFI.requiresCommodite, AFI.Autoroute),
                (AFI.eligibleForIncitation, AFI.Subvention),
                (AFI.eligibleForIncitation, AFI.PrimeDeveloppementRegional),
            ],
        ),
        (
            "Textile",
            {
                "fr": "Textile et habillement",
                "en": "Textile and apparel",
                "ar": "النسيج والملابس",
                "ar-TN": "nassij / khiyata / textile",
                "ar-DZ": "nassij",
                "ar-LY": "nasij",
                "de": "Textil und Bekleidung",
                "tr": "Tekstil ve hazır giyim",
            },
            {"fr": ["textile", "confection"], "ar-TN": ["nassij", "7wayej", "textile"]},
            [
                (AFI.requiresOrganisme, AFI.APII),
                (AFI.requiresOrganisme, AFI.CEPEX),
                (AFI.requiresCommodite, AFI.Assainissement),
                (AFI.requiresCommodite, AFI.Port),
                (AFI.requiresCommodite, AFI.Autoroute),
                (AFI.eligibleForIncitation, AFI.ExonerationFiscale),
            ],
        ),
        (
            "MecaniqueElectrique",
            {
                "fr": "Industries mécaniques et électriques",
                "en": "Mechanical and electrical industries",
                "ar": "الصناعات الميكانيكية والكهربائية",
                "ar-TN": "mecanique w electrique",
                "ar-DZ": "mecanique",
                "ar-LY": "mikanika",
                "de": "Maschinenbau und Elektroindustrie",
                "tr": "Makine ve elektrik sanayi",
            },
            {"fr": ["mécanique", "électrique", "IME"], "ar-TN": ["mecanique", "electrique"]},
            [
                (AFI.requiresOrganisme, AFI.APII),
                (AFI.requiresOrganisme, AFI.TIA),
                (AFI.requiresCommodite, AFI.ElectriciteHauteTension),
                (AFI.requiresCommodite, AFI.GazNaturel),
                (AFI.requiresCommodite, AFI.Port),
                (AFI.eligibleForIncitation, AFI.PrimeInvestissement),
            ],
        ),
        (
            "TIC",
            {
                "fr": "Technologies de l'information et de la communication (TIC)",
                "en": "Information and communication technologies (ICT)",
                "ar": "تكنولوجيا المعلومات والاتصال",
                "ar-TN": "informatique / TIC",
                "ar-DZ": "informatique",
                "ar-LY": "tiqniya",
                "de": "Informations- und Kommunikationstechnik (IKT)",
                "tr": "Bilgi ve iletişim teknolojileri",
            },
            {"fr": ["TIC", "numérique", "offshoring"], "ar-TN": ["tic", "info", "dev"]},
            [
                (AFI.requiresOrganisme, AFI.APII),
                (AFI.requiresOrganisme, AFI.TIA),
                (AFI.requiresCommodite, AFI.FibreOptique),
                (AFI.requiresCommodite, AFI.Aeroport),
                (AFI.eligibleForIncitation, AFI.ExonerationFiscale),
                (AFI.eligibleForIncitation, AFI.Subvention),
            ],
        ),
        (
            "Logistique",
            {
                "fr": "Logistique et transport",
                "en": "Logistics and transport",
                "ar": "اللوجستيك والنقل",
                "ar-TN": "logistique / na9l",
                "ar-DZ": "logistique",
                "ar-LY": "lujistiya",
                "de": "Logistik und Transport",
                "tr": "Lojistik ve taşımacılık",
            },
            None,
            [
                (AFI.requiresOrganisme, AFI.AFI),
                (AFI.requiresOrganisme, AFI.CEPEX),
                (AFI.requiresCommodite, AFI.Port),
                (AFI.requiresCommodite, AFI.Autoroute),
                (AFI.requiresCommodite, AFI.Aeroport),
                (AFI.eligibleForIncitation, AFI.ExonerationFiscale),
            ],
        ),
    ]
    for name, labels, alt_labels, links in sectors:
        add_ind(name, AFI.SecteurActivite, labels, alt_labels, extra=links)

    # 5. Lieux (Industrial Zones)
    add_ind(
        "ZISfax",
        AFI.Lieu,
        {
            "fr": "Zone industrielle de Sfax",
            "en": "Sfax Industrial Zone",
            "ar": "المنطقة الصناعية بصفاقس",
            "ar-TN": "manta9a sina3iya Sfax",
            "ar-DZ": "Sfax",
            "ar-LY": "Sfax",
            "de": "Industriegebiet Sfax",
            "tr": "Sfax Sanayi Bölgesi",
        },
        {"fr": ["Sfax"], "ar-TN": ["sfax", "sfe9es"]},
        extra=[
            (AFI.mariadbTable, Literal("carte_v_zones")),
            (AFI.governorateCode, Literal("SFAX")),
            (AFI.hasCommodite, AFI.Port),
            (AFI.hasCommodite, AFI.Autoroute),
            (AFI.hasCommodite, AFI.Assainissement),
        ],
    )
    add_ind(
        "ZIBenArous",
        AFI.Lieu,
        {
            "fr": "Zone industrielle de Ben Arous (El Mghira)",
            "en": "Ben Arous Industrial Zone (El Mghira)",
            "ar": "المنطقة الصناعية ببن عروس (المغيرة)",
            "ar-TN": "Ben Arous / Mghira",
            "ar-DZ": "Ben Arous",
            "ar-LY": "Ben Arous",
            "de": "Industriegebiet Ben Arous",
            "tr": "Ben Arous Sanayi Bölgesi",
        },
        {"fr": ["Ben Arous", "Mghira"], "ar-TN": ["ben arous", "mghira"]},
        extra=[
            (AFI.mariadbTable, Literal("carte_v_zones")),
            (AFI.governorateCode, Literal("BEN_AROUS")),
            (AFI.hasCommodite, AFI.Autoroute),
            (AFI.hasCommodite, AFI.ElectriciteHauteTension),
            (AFI.hasCommodite, AFI.GazNaturel),
        ],
    )

    # 6. Lots (sample bridge individuals to carte_v_lots)
    add_ind(
        "LotIndustrielExemple",
        AFI.Lot,
        {
            "fr": "Lot industriel aménagé",
            "en": "Serviced industrial plot",
            "ar": "مقسم صناعي مهيأ",
            "ar-TN": "9at3a sina3iya mouhay2a",
            "ar-DZ": "9at3a sina3iya",
            "ar-LY": "qit3a sina3iya",
            "de": "Erschlossenes Industriegrundstück",
            "tr": "Altyapılı sanayi parseli",
        },
        {"fr": ["terrain industriel", "lot disponible"], "ar-TN": ["9at3a", "ardh", "terrain"]},
        extra=[
            (AFI.mariadbTable, Literal("carte_v_lots")),
            (AFI.locatedIn, AFI.ZISfax),
        ],
    )

    # 7. Demarches
    demarches = [
        ("DepotDossier", {"fr": "Dépôt du dossier de demande", "en": "Application file submission", "ar": "إيداع ملف المطلب", "ar-TN": "sabban dossier", "ar-DZ": "ida3 dossier", "ar-LY": "taqdim malaf", "de": "Antragseinreichung", "tr": "Başvuru dosyası teslimi"}),
        ("PaiementRedevance", {"fr": "Paiement des frais et redevances", "en": "Payment of fees", "ar": "خلاص المعاليم", "ar-TN": "khalas el ma3alim", "ar-DZ": "khalas", "ar-LY": "daf3 rusum", "de": "Gebührenzahlung", "tr": "Ücret ödemesi"}),
        ("SignatureContrat", {"fr": "Signature de la promesse ou du contrat de vente", "en": "Signing of promise or sale contract", "ar": "إمضاء عقد البيع", "ar-TN": "imda2 contrat", "ar-DZ": "imda aqd", "ar-LY": "tawqi3 aqd", "de": "Vertragsunterzeichnung", "tr": "Sözleşme imzalama"}),
        ("ImmatriculationFonciere", {"fr": "Inscription à la Conservation Foncière", "en": "Land registry registration", "ar": "الترسيم بالملكية العقارية", "ar-TN": "tarsim fel CPF", "ar-DZ": "tarsim", "ar-LY": "tasjil", "de": "Grundbucheintragung", "tr": "Tapu tescili"}),
    ]
    for name, labels in demarches:
        add_ind(name, AFI.Demarche, labels)

    # 8. Projet
    add_ind(
        "ProjetIndustriel",
        AFI.Projet,
        {
            "fr": "Projet industriel",
            "en": "Industrial project",
            "ar": "مشروع صناعي",
            "ar-TN": "machrou3 sina3i",
            "ar-DZ": "machrou3 sina3i",
            "ar-LY": "mashru3 sina3i",
            "de": "Industrieprojekt",
            "tr": "Sanayi projesi",
        },
        {"fr": ["projet", "investissement"], "ar-TN": ["machrou3", "ma3mel"]},
        extra=[
            (AFI.targetsSecteur, AFI.Agroalimentaire),
            (AFI.usesService, AFI.ServiceAcquisitionLot),
        ],
    )

    # 9. All 8 AFI Services (BF22-BF24)
    services = [
        (
            "ServiceAcquisitionLot",
            {
                "fr": "Acquisition d'un lot industriel",
                "en": "Acquisition of an industrial plot",
                "ar": "اقتناء مقسم صناعي",
                "ar-TN": "chira2 9at3a / acquisition lot",
                "ar-DZ": "chira 9at3a",
                "ar-LY": "shira qit3a",
                "de": "Erwerb eines Industriegrundstücks",
                "tr": "Sanayi parseli satın alma",
            },
            {"fr": ["acquisition", "acheter un terrain", "achat lot"], "ar-TN": ["nechri 9at3a", "nechri ardh", "chira2"]},
            "Demande écrite adressée au PDG de l'AFI; Copie CIN ou Passeport du gérant; Statuts de la société / Registre National des Entreprises (RNE); Étude technico-économique du projet; Attestation de dépôt de déclaration d'investissement (APII/APIA/TIA).",
            "Projet industriel ou de services liés à l'industrie conforme à la vocation de la zone; engagement de réalisation dans les délais contractuels (24 mois).",
            "Frais d'étude de dossier et prix de cession fixé par m² selon la zone industrielle (voir grille tarifaire AFI).",
            "Siège central de l'AFI (Tunis) ou Directions Régionales de l'AFI.",
            "https://www.afi.nat.tn/fr/services/acquisition-lot",
            [AFI.DepotDossier, AFI.PaiementRedevance, AFI.SignatureContrat],
        ),
        (
            "ServiceVenteEncheres",
            {
                "fr": "Vente aux enchères publiques",
                "en": "Public auction sale",
                "ar": "البيع بالمزاد العلني",
                "ar-TN": "mazad 3alani / vente aux enchères",
                "ar-DZ": "mazad alani",
                "ar-LY": "mazad alani",
                "de": "Öffentliche Versteigerung",
                "tr": "Açık artırma satışı",
            },
            {"fr": ["enchères", "adjudication"], "ar-TN": ["mazad", "encheres"]},
            "Cahier des charges retiré et signé; Cautionnement bancaire provisoire (chèque certifié ou garantie bancaire); Copie CIN / RNE; Offre financière sous pli fermé.",
            "Respect des conditions du cahier des charges de l'appel d'offres / enchères et dépôt avant la date limite.",
            "Prix de retrait du cahier des charges + cautionnement provisoire (généralement 5% à 10% de la mise à prix).",
            "Siège central de l'AFI ou Bureau d'ordre central selon l'avis d'appel.",
            "https://www.afi.nat.tn/fr/services/vente-aux-encheres",
            [AFI.DepotDossier, AFI.PaiementRedevance, AFI.SignatureContrat],
        ),
        (
            "ServiceAttestationSituationFonciere",
            {
                "fr": "Attestation de situation foncière",
                "en": "Land status certificate",
                "ar": "شهادة في الوضعية العقارية",
                "ar-TN": "chahada f wadha3iya 3a9ariya",
                "ar-DZ": "chahada 3a9ariya",
                "ar-LY": "shahada aqariya",
                "de": "Grundstücksstatusbescheinigung",
                "tr": "Tapu durum belgesi",
            },
            {"fr": ["situation foncière", "attestation foncière"], "ar-TN": ["chahada 3a9ariya", "situation fonciere"]},
            "Demande écrite signée par le propriétaire/promoteur; Copie du contrat de vente ou promesse; Copie CIN ou RNE.",
            "Lot relevant d'une zone industrielle aménagée par l'AFI; dossier juridique à jour.",
            "Timbre fiscal et frais administratifs de délivrance selon barème AFI en vigueur.",
            "Siège central de l'AFI (Direction Juridique et Foncière) ou Direction Régionale.",
            "https://www.afi.nat.tn/fr/services/attestation-situation-fonciere",
            [AFI.DepotDossier, AFI.PaiementRedevance],
        ),
        (
            "ServiceAttestationInsertionHypotheque",
            {
                "fr": "Attestation d'insertion d'hypothèque",
                "en": "Mortgage registration certificate",
                "ar": "شهادة إدراج رهن عقاري",
                "ar-TN": "chahada rahn 3a9ari / hypotheque",
                "ar-DZ": "chahada rahn",
                "ar-LY": "shahada rahn",
                "de": "Hypothekeneintragungsbescheinigung",
                "tr": "İpotek tescil belgesi",
            },
            {"fr": ["hypothèque", "insertion hypothèque"], "ar-TN": ["rahn", "hypotheque", "credit bancaire"]},
            "Demande de l'acquéreur ou de la banque; Accord de financement bancaire; Copie du contrat de vente AFI; État des paiements soldés ou échéancier validé.",
            "Accord préalable de l'AFI pour l'affectation hypothécaire au profit de l'établissement financier finançant le projet industriel.",
            "Frais administratifs de traitement AFI (hors droits d'enregistrement et de conservation foncière).",
            "Siège central de l'AFI (Direction Juridique) ou Direction Régionale.",
            "https://www.afi.nat.tn/fr/services/attestation-insertion-hypotheque",
            [AFI.DepotDossier, AFI.PaiementRedevance, AFI.ImmatriculationFonciere],
        ),
        (
            "ServiceAttestationMainlevee",
            {
                "fr": "Attestation de mainlevée",
                "en": "Release of mortgage / lien certificate",
                "ar": "شهادة رفع اليد",
                "ar-TN": "raf3 el yad / mainlevee",
                "ar-DZ": "raf3 el yad",
                "ar-LY": "raf3 al yad",
                "de": "Löschungsbewilligung",
                "tr": "İpotek fekki belgesi",
            },
            {"fr": ["mainlevée", "levée d'hypothèque", "levée de clause"], "ar-TN": ["raf3 el yad", "mainlevee"]},
            "Demande écrite du bénéficiaire; Quitus de paiement intégral du prix du lot; Procès-verbal de constatation de réalisation du projet (entrée en production).",
            "Paiement intégral du prix du terrain et respect des obligations d'investissement et de mise en valeur.",
            "Frais de dossier administratifs AFI + timbre fiscal.",
            "Siège central de l'AFI ou Direction Régionale compétente.",
            "https://www.afi.nat.tn/fr/services/attestation-mainlevee",
            [AFI.DepotDossier, AFI.PaiementRedevance, AFI.ImmatriculationFonciere],
        ),
        (
            "ServiceActePrecision",
            {
                "fr": "Acte de précision",
                "en": "Deed of clarification / boundary rectification",
                "ar": "عقد توضيحي / ضبط حدود",
                "ar-TN": "3a9d tawdhi7i / acte de precision",
                "ar-DZ": "aqd tawdihi",
                "ar-LY": "aqd tawdihi",
                "de": "Klarstellungsurkunde",
                "tr": "Düzeltme / Açıklama senedi",
            },
            {"fr": ["acte de précision", "rectification"], "ar-TN": ["acte de precision", "ta7did"]},
            "Demande motivée; Copie du contrat initial enregistré; Plan topographique définitif / PV de bornage OTE; Copie RNE / CIN.",
            "Nécessité de préciser la contenance définitive, le numéro de titre foncier ou les limites exactes suite au morcellement définitif.",
            "Frais de rédaction et d'enregistrement selon barème légal en vigueur.",
            "Siège central de l'AFI (Direction Juridique et Foncière).",
            "https://www.afi.nat.tn/fr/services/acte-de-precision",
            [AFI.DepotDossier, AFI.SignatureContrat, AFI.ImmatriculationFonciere],
        ),
        (
            "ServiceAutorisationVente",
            {
                "fr": "Autorisation de vente / cession",
                "en": "Authorization to sell / transfer",
                "ar": "ترخيص في البيع / التفويت",
                "ar-TN": "rokhsat bi3 / autorisation de vente",
                "ar-DZ": "rokhsat bi3",
                "ar-LY": "idhn bi3",
                "de": "Verkaufsgenehmigung",
                "tr": "Satış / Devir izni",
            },
            {"fr": ["autorisation de vente", "cession", "revente"], "ar-TN": ["rokhsat bi3", "bi3 9at3a", "cession"]},
            "Demande écrite du cédant; Engagement et dossier du nouvel acquéreur (RNE, étude du projet, attestation APII/TIA); Quitus financier envers l'AFI.",
            "Le nouvel acquéreur doit exercer une activité industrielle ou de services éligible et reprendre les engagements contractuels.",
            "Frais d'étude de cession et redevance administrative AFI.",
            "Siège central de l'AFI (Commission d'attribution / Direction Générale).",
            "https://www.afi.nat.tn/fr/services/autorisation-vente",
            [AFI.DepotDossier, AFI.PaiementRedevance, AFI.SignatureContrat],
        ),
        (
            "ServiceCopieConforme",
            {
                "fr": "Copie conforme de document",
                "en": "Certified true copy",
                "ar": "نسخة مطابقة للأصل",
                "ar-TN": "copie conforme / noskha motab9a",
                "ar-DZ": "noskha motabiqa",
                "ar-LY": "nuskha mutabiqa",
                "de": "Beglaubigte Kopie",
                "tr": "Aslı gibidir onaylı suret",
            },
            {"fr": ["copie conforme", "duplicata"], "ar-TN": ["copie conforme", "noskha"]},
            "Demande écrite précisant la référence du contrat ou document; Copie CIN ou procuration légale.",
            "Demandeur dûment habilité (propriétaire, gérant ou mandataire légal).",
            "Timbre fiscal et frais de reproduction administrative.",
            "Bureau d'ordre / Direction Régionale de l'AFI détenant le dossier.",
            "https://www.afi.nat.tn/fr/services/copie-conforme",
            [AFI.DepotDossier, AFI.PaiementRedevance],
        ),
    ]

    for name, labels, alt_labels, docs, conds, fees, loc, url, demarche_list in services:
        extra: list[tuple[URIRef, object]] = [
            (AFI.requiredDocuments, Literal(docs, lang="fr")),
            (AFI.conditions, Literal(conds, lang="fr")),
            (AFI.fees, Literal(fees, lang="fr")),
            (AFI.depositLocation, Literal(loc, lang="fr")),
            (AFI.sourceUrl, Literal(url, datatype=XSD.anyURI)),
            (AFI.handledByOrganisme, AFI.AFI),
        ]
        for dem in demarche_list:
            extra.append((AFI.involvesDemarche, dem))
        add_ind(name, AFI.ServiceAFI, labels, alt_labels, extra=extra)


def build_ontology(output_path: Path = OUTPUT_PATH) -> Graph:
    """Build the AFI Dalila OWL 2 graph and serialize it as Turtle."""
    g = Graph()
    g.bind("afi", AFI)
    g.bind("owl", OWL)
    g.bind("rdf", RDF)
    g.bind("rdfs", RDFS)
    g.bind("skos", SKOS)
    g.bind("xsd", XSD)
    g.bind("dcterms", DCTERMS)

    _define_schema(g)
    _populate_individuals(g)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    g.serialize(destination=str(output_path), format="turtle")
    return g


if __name__ == "__main__":
    graph = build_ontology()
    print(f"Generated {OUTPUT_PATH} with {len(graph)} triples.")
