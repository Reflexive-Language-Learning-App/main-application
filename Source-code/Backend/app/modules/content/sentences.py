"""Spanish sentence composition from released Track A senses."""

from dataclasses import dataclass
from functools import lru_cache
from uuid import UUID

from .words import make_word_id
from .topics import topics as catalogue_topics


@dataclass(frozen=True)
class Example:
    key: str
    vocabulary: UUID
    support: tuple[tuple[str, UUID], ...]
    target: UUID
    chunks: tuple[str, ...]
    translation: str
    infinitive: str

    @property
    def pattern(self):
        return self.chunks[1]

    @property
    def sentence(self):
        return " ".join(self.chunks)

    @property
    def solution(self):
        return self.sentence + "."

    @property
    def prompt(self):
        return f"{self.chunks[0]} ___ {self.chunks[2]} {self.chunks[3]}."

    @property
    def required(self):
        return {self.vocabulary, self.target, *(uid for _, uid in self.support)}


@lru_cache(maxsize=256)
def sense(word, pos):
    return make_word_id("es", word, None, pos + ".1")


# Plural forms allow natural bare count nouns without introducing an article.
FOODS = {
    "pan": "bread",
    "carne": "meat",
    "huevo": "eggs",
    "agua": "water",
    "vino": "wine",
    "cerveza": "beer",
    "comida": "food",
    "plato": "plates",
    "café": "coffee",
    "queso": "cheese",
    "azúcar": "sugar",
    "arroz": "rice",
}
ACTIONS = {
    "comprar": ("buy", "shop", tuple(FOODS)),
    "vender": ("sell", "shop", ("pan", "queso", "café", "vino", "comida", "huevo")),
    "beber": ("drink", "cook", ("agua", "café", "vino", "cerveza")),
    "comer": ("eat", "cook", ("pan", "carne", "queso", "arroz", "huevo")),
    "cocinar": ("cook", "cook", ("carne", "arroz", "huevo")),
    "cortar": ("cut", "cook", ("pan", "queso", "carne")),
    "calentar": ("heat", "cook", ("agua", "comida", "arroz", "café")),
    "freír": ("fry", "cook", ("huevo", "carne")),
}
# Time, target lemma, finite form and matched English fragments.
FRAMES = (
    ("hoy", "querer", "quiero", "I want to", "today"),
    ("mañana", "querer", "queremos", "We want to", "tomorrow"),
    ("hoy", "necesitar", "necesitamos", "We need to", "today"),
    ("mañana", "necesitar", "necesito", "I need to", "tomorrow"),
    ("después", "poder", "podemos", "We can", "afterwards"),
    ("hoy", "preferir", "prefiero", "I prefer to", "today"),
    ("siempre", "preferir", "preferimos", "We always prefer to", ""),
    ("nunca", "querer", "quiero", "I never want to", ""),
)


def examples():
    for action, (meaning, topic, objects) in ACTIONS.items():
        for word in objects:
            surface = word + "s" if word in ("huevo", "plato") else word
            for time, lemma, form, subject, ending in FRAMES:
                yield Example(
                    f"food-v2-{time}-{form}-{action}-{word}",
                    sense(word, "noun"),
                    (("when", sense(time, "adv")), (topic, sense(action, "verb"))),
                    sense(lemma, "verb"),
                    (time.capitalize(), form, action, surface),
                    f"{subject} {meaning} {FOODS[word]} {ending}".rstrip() + ".",
                    lemma,
                )


FOOD = {item.key: item for item in examples()}


# Each published inventory has one home topic. A support link never publishes
# the same exercise under another topic.
SENTENCE_BANKS = {"es": {"food": FOOD}}


# Grammar, not an inventory of translations. Restrict the article rules to
# the reviewed topic senses (the frequency list also contains function words).
MASCULINE = set(
    "juez agua día mapa problema idioma clima planeta sistema periodista artista colega poema programa".split()
)
FEMININE = set(
    "madre frase mano piel pared flor noche llave salud sangre nube calle actriz ley voz paz radio televisión cárcel clase parte gente carne imagen muerte luz vez".split()
)


def article(noun):
    feminine = noun.endswith(("a", "ción", "sión", "dad", "tad", "umbre", "ez"))
    return "la" if noun in FEMININE or feminine and noun not in MASCULINE else "el"


def gloss(word):
    cue = word.primary_english_gloss
    if word.target_word == "rápido" and "fast" in cue:
        return "fast"
    if word.target_word == "mejorar" and "improve" in cue:
        return "improve"
    return (
        cue.split(",")[0].split(" / ")[0].split(" or ")[0].strip().removeprefix("to ")
    )


# Transitive infinitives need suitable complements. The noun must itself
# be installed, and is linked to its vocabulary lesson.
OBJECTS = {
    "cortar mezclar calentar freír pelar": ("food", "huevo"),
    "apagar conectar actualizar": ("objects", "teléfono"),
    "lavar": ("food", "plato"),
    "limpiar": ("house", "casa"),
    "despertar vestir": ("family", "bebé"),
    "cruzar": ("city", "calle"),
    "explicar analizar investigar comprobar entender": ("plan", "problema"),
    "concentrar": ("science", "energía"),
    "fabricar": ("house", "mesa"),
    "empezar continuar acabar mejorar financiar": ("plan", "proyecto"),
    "pagar": ("money", "deuda"),
    "comprar vender": ("school", "libro"),
    "aumentar": ("work", "salario"),
    "gastar ahorrar": ("money", "dinero"),
    "comunicar olvidar reconocer recordar imaginar": ("messages", "mensaje"),
    "ver mirar observar": ("sky", "luna"),
    "oír escuchar": ("music", "canción"),
    "tocar oler": ("nature", "flor"),
    "publicar compartir enviar borrar copiar": ("messages", "mensaje"),
}
COMPLEMENT = {v: pair for verbs, pair in OBJECTS.items() for v in verbs.split()}


@lru_cache(maxsize=1)
def noun_contexts():
    # Assign overlapping senses different contexts using the full catalogue,
    # so withdrawing another card cannot change a saved exercise.
    homes = {}
    for key, (_, _, ids) in catalogue_topics("es", include_refills=True).items():
        for uid in ids:
            homes.setdefault(uid, []).append(key)
    return homes


def phrases(home, word):
    """Yield Spanish and English predicate halves plus their support senses."""
    text, meaning = word.target_word, gloss(word)
    if word.pos == "noun":
        if home in ("days", "months"):
            yield "viajar", "en tren", "travel by train", (
                ("move", sense("viajar", "verb")),
                ("transport", sense("tren", "noun")),
            )
            yield "trabajar", "en casa", "work at home", (
                ("routine", sense("trabajar", "verb")),
                ("house", sense("casa", "noun")),
            )
            return
        if home == "family" and text != "niña":
            yield "ver", f"a mi {text}", f"see my {meaning}", (
                ("senses", sense("ver", "verb")),
            )
        if home == "animals":
            yield "ver", f"{article(text)} {text}", f"see the {meaning}", (
                ("senses", sense("ver", "verb")),
            )
        if home == "places":
            yield "visitar", f"{article(text)} {text}", f"visit the {meaning}", (
                ("common", sense("visitar", "verb")),
            )
        if home == "common":
            verbs = (("escribir", "write about", "study"),)
        else:
            homes = noun_contexts().get(word.id, [home])
            options = (
                ("leer", "read about", "study"),
                ("hablar", "talk about", "talk"),
                ("aprender", "learn about", "study"),
            )
            verbs = (
                options[:2]
                if len(homes) == 1
                else (options[homes.index(home) % len(options)],)
            )
        bare = text in {
            "internet",
            "energía",
            "paz",
            "justicia",
            "democracia",
            "amor",
            "odio",
            "música",
            "literatura",
            "ciencia",
            "historia",
            "salud",
            "amistad",
            "fútbol",
            "tecnología",
            "turismo",
            "tráfico",
            "dinero",
            "educación",
            "libertad",
            "felicidad",
            "solidaridad",
            "bienestar",
            "arquitectura",
            "periodismo",
        }
        for verb, english, topic in verbs:
            obj = text if text == "internet" else f"{article(text)} {text}"
            yield verb, "sobre " + obj, english + (
                " " if bare else " the "
            ) + meaning, ((topic, sense(verb, "verb")),)
    elif word.pos == "verb":
        if home == "cook" and text in ("beber", "comer", "cocinar"):
            yield text, "en casa", meaning + " at home", (
                ("house", sense("casa", "noun")),
            )
        elif home == "memory" and text in ("recordar", "olvidar", "aprender"):
            yield text, "la palabra", meaning + " the {object}", (
                ("messages", sense("palabra", "noun")),
            )
        elif home == "senses" and text == "escuchar":
            yield text, "la música", meaning + " the {object}", (
                ("music", sense("música", "noun")),
            )
        elif text in COMPLEMENT:
            topic, noun = COMPLEMENT[text]
            uid = sense(noun, "noun")
            yield text, (
                "al bebé" if noun == "bebé" else f"{article(noun)} {noun}"
            ), meaning + " the {object}", ((topic, uid),)
        elif text == "dudar":
            yield text, "menos", meaning + " less", ()
        elif text == "costar":
            yield "costar", "menos", "cost less", ()
        else:
            yield text, "más", meaning + " more", ()
    elif word.pos == "adj":
        if home == "language":
            yield "estudiar", text, "study " + meaning, (
                ("study", sense("estudiar", "verb")),
            )
        elif home == "frequency":
            yield "hacer", f"un pago {text}", f"make a {meaning} payment", (
                ("common", sense("hacer", "verb")),
                ("common", sense("pago", "noun")),
            )
        elif home == "senses":
            yield "comprar", f"pan {text}", f"buy {meaning} bread", (
                ("shop", sense("comprar", "verb")),
                ("food", sense("pan", "noun")),
            )
        elif home in ("personality", "work"):
            yield "ser", "más " + text, "be more " + meaning, (
                ("common", sense("ser", "verb")),
            )
        else:
            noun = "mensaje" if home == "messages" else "coche"
            topic = "messages" if noun == "mensaje" else "transport"
            indefinite = "an" if meaning[0].lower() in "aeiou" else "a"
            verb, en, source = (
                ("enviar", "send", "publish")
                if home == "messages"
                else ("tener", "have", "common")
            )
            yield verb, f"un {noun} {text}", f"{en} {indefinite} {meaning} {{object}}", (
                (source, sense(verb, "verb")),
                (topic, sense(noun, "noun")),
            )
    elif word.pos == "adv":
        if text == "tarde":
            yield "trabajar", "hasta tarde", "work until late", (
                ("routine", sense("trabajar", "verb")),
            )
        elif home == "frequency":
            yield "trabajar", "en casa", "work at home", (
                ("routine", sense("trabajar", "verb")),
                ("house", sense("casa", "noun")),
            )
        elif home == "position":
            yield "trabajar", text, "work " + {
                "arriba": "upstairs",
                "abajo": "downstairs",
                "cerca": "nearby",
                "lejos": "far away",
            }.get(text, meaning), (("routine", sense("trabajar", "verb")),)
        else:
            yield "viajar", "en tren", "travel by train", (
                ("move", sense("viajar", "verb")),
                ("transport", sense("tren", "noun")),
            )


def generate(home, word, words):
    for verb, obj, english, supports in phrases(home, word):
        if "{object}" in english and supports[-1][1] not in words:
            continue
        if "{object}" in english:
            english = english.format(object=gloss(words[supports[-1][1]]))
        for time, lemma, form, subject, ending in FRAMES:
            links = (("when", sense(time, "adv")),) + supports
            if word.pos == "adv" and home != "position" and word.target_word != "tarde":
                if time in ("siempre", "nunca"):
                    continue
                time = word.target_word
                links = supports
                if time == "ayer":
                    if lemma != "querer":
                        continue
                    form, subject = (
                        ("quería", "I wanted to")
                        if form == "quiero"
                        else ("queríamos", "We wanted to")
                    )
                ending = gloss(word)
                if time in ("siempre", "nunca", "normalmente", "generalmente"):
                    pronoun, rest = subject.split(" ", 1)
                    subject, ending = f"{pronoun} {ending} {rest}", ""
                    if lemma == "poder":
                        subject = f"{pronoun} {rest} {gloss(word)}"
            if verb == "costar":
                if form != "podemos":
                    continue
                form, subject = "puede", "It can"
            if home in ("days", "months"):
                if time in ("siempre", "nunca"):
                    continue
                prep, en = ("el", "on") if home == "days" else ("en", "in")
                time, ending = f"{prep} {word.target_word}", f"{en} {gloss(word)}"
                links = supports
            target = sense(lemma, "verb")
            chunks = (time.capitalize(), form, verb, obj)
            yield Example(
                f"es3-{word.id}-{' '.join(chunks)}",
                word.id,
                links,
                target,
                chunks,
                f"{subject} {english} {ending}".rstrip() + ".",
                lemma,
            )


def sentence_banks(language, topics, words, active, only=None):
    """Build per request from the current release. Never cache account membership."""
    curated = {i for k, (_, _, ids) in topics.items() if k != "common" for i in ids}
    banks = {}
    for home, (_, _, members) in topics.items():
        if language != "es" or only is not None and home != only:
            continue
        # Keep the original Food identifiers for issued attempts and retries.
        original = SENTENCE_BANKS[language].get(home, {})
        bank = {k: ex for k, ex in original.items() if ex.required <= active}
        for uid in members:
            if uid not in words or uid not in active:
                continue
            if home == "common" and (
                words[uid].pos != "noun"
                or uid not in curated
                or uid in catalogue_topics("es")["months"][2]
            ):
                continue
            for ex in generate(home, words[uid], words):
                if ex.required <= active:
                    bank[ex.key] = ex
        if bank or home in SENTENCE_BANKS[language]:
            banks[home] = bank
    return banks
