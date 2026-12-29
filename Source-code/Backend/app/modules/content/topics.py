"""Spanish starter catalogue. An empty list explicitly means coming soon."""

from functools import lru_cache
from sqlalchemy import select
from .models import Vocabulary
from .words import make_word_id

# Titles can change independently of topic keys. Default sense is noun.1.
SPANISH = """
Everyday life/People
family Family: madre padre hijo hermano abuelo tío abuela.n2 niña.n2 bebé
friends Relationships: amigo vecino pareja novio compañero cariño confianza
body Body parts: mano ojo cabeza boca cara brazo pie espalda cuello piel pelo dedo.n2 hueso labio
hello Introducing yourself:
appearance Physical appearance:
personality Personality:
hobbies Talking about hobbies:
makingfriends Making friends:
Everyday life/Home
house Around the house: casa puerta ventana mesa cama pared habitación jardín piso cocina silla espejo
routine Daily routine: dormir.v despertar.v descansar.v lavar.v limpiar.v trabajar.v comer.v vestir.v
clothes Clothing:
objects Household objects: tarjeta caja bolsa teléfono objeto llave reloj botella
rent Renting an apartment:
furniture Furniture:
bathroom Bathroom essentials:
tools Tools and equipment:
Everyday life/Food and drink
food Food and drink: pan carne huevo agua vino cerveza comida plato café queso azúcar arroz
cook Cooking: comer.v beber.v cocinar.v cortar.v mezclar.v calentar.v freír.v pelar.v
fruit Fruit:
vegetables Vegetables:
utensils Kitchen utensils:
restaurant Ordering food:
Everyday life/Wellbeing
health Health: hospital médico enfermedad dolor tratamiento salud sangre
feelings Feelings: miedo alegría sorpresa vergüenza felicidad amor odio esperanza
clinic At the doctor:
emergency Emergency assistance:
appointment Making appointments:
Our world/Time
days Days of the week: lunes martes miércoles jueves viernes sábado domingo
months Months: enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre
time Units of time: hora minuto día semana mes año década siglo
when When: ayer.d hoy.d mañana.d siempre.d nunca.d después.d pronto.d tarde.d
clock Telling the time:
frequency Frequency: siempre.d nunca.d normalmente.d generalmente.d frecuencia
Our world/Outdoors
nature Landscapes: río lago mar montaña bosque isla costa árbol flor playa
sky The sky: sol luna estrella cielo planeta universo
weather Weather: lluvia calor clima temperatura aire sol tormenta
animals Animals: gato caballo león perro.n2 animal
seasons Seasons:
pets Domestic animals:
wild Wild animals:
birds Birds:
Our world/Description
colors Colours: rojo.a verde.a azul.a blanco.a negro.a
opposites Opposites: grande.a pequeño.a largo.a corto.a rápido.a lento.a nuevo.a viejo.a
shapes Shapes:
Getting around/In town
city Around town: calle plaza parque barrio edificio puente museo iglesia
places Public places: museo iglesia escuela hospital biblioteca
position Location: aquí.d allí.d dentro.d fuera.d arriba.d abajo.d cerca.d lejos.d
directions Asking for directions:
compass Directions: izquierda derecha norte sur oeste
bus Taking public transport:
Getting around/Travel
travel Travel basics: viaje aeropuerto hotel mapa turismo vuelo
transport Transport: avión tren barco coche vehículo transporte tráfico camión autobús bicicleta
move Movement: caminar.v correr.v saltar.v volar.v subir.v bajar.v cruzar.v viajar.v
hotel Booking a hotel:
airport At the airport:
countries Countries and nationalities:
Learning and work/Education
school School: escuela alumno profesor libro examen tarea biblioteca
study Studying: leer.v escribir.v estudiar.v aprender.v enseñar.v practicar.v explicar.v
language Languages: idioma español.a inglés.a francés.a chino.a traducción frase letra
numbers Counting:
Learning and work/Grammar
pronouns Personal pronouns:
articles Articles and gender:
possessives Possessives:
negative Negation:
links Connecting words:
prepositions Prepositions:
Learning and work/Verbs
ser Ser versus estar:
tener Tener expressions:
present Present tense:
past Past tense:
future Future tense:
reflexive Reflexive verbs:
irregular Irregular verbs:
Learning and work/Working life
work Workplace: trabajo oficina empresa jefe empleado salario contrato
jobs Professions: abogado periodista escritor ingeniero actor músico artista científico
plan Planning: plan proyecto objetivo decisión problema solución idea propuesta
interview Job interview:
problems Problem solving: problema solución analizar.v investigar.v comprobar.v
Learning and work/Money
money Money: dinero precio banco moneda euro dólar crédito deuda
shop Shopping: comprar.v vender.v pagar.v gastar.v ahorrar.v costar.v cobrar.v
checkout At the checkout:
market At the supermarket:
Communication/Connecting
messages Messages: mensaje llamada teléfono carta conversación pregunta respuesta palabra
talk Speaking: hablar.v preguntar.v responder.v escuchar.v gritar.v cantar.v comunicar.v
relationships People and occasions: fiesta cumpleaños festival matrimonio tradición celebración boda
greet Greetings:
questions Asking basic questions:
polite Polite expressions:
phone Making a phone call:
instructions Giving instructions:
Communication/Mind and senses
mind Thinking: pensar.v creer.v recordar.v olvidar.v entender.v imaginar.v dudar.v
senses Senses: ver.v mirar.v observar.v oír.v escuchar.v tocar.v
change Change: empezar.v continuar.v acabar.v cambiar.v mejorar.v aumentar.v crecer.v
opinions Giving an opinion:
memory Memory: recordar.v olvidar.v memoria reconocer.v aprender.v
preferences Expressing preferences:
comparisons Comparisons:
Culture and leisure/Entertainment
sports Sports: deporte fútbol equipo jugador estadio gol campeón victoria entrenador entrenamiento medalla
music Music: música canción voz sonido ritmo instrumento concierto
film Film and theatre: cine película teatro escena actor espectáculo
books Literature: autor cuento poema poesía literatura capítulo página
Culture and leisure/Media
news Media: prensa radio televisión entrevista artículo
digital Online: internet tecnología pantalla software código usuario
publish Digital actions: publicar.v compartir.v enviar.v borrar.v copiar.v conectar.v
devices Electronic devices:
Society and knowledge/Public life
government Government: gobierno presidente ministro congreso elección voto democracia partido
law Law: ley juez tribunal justicia policía prisión crimen
history History: historia rey reino imperio guerra batalla paz revolución
conflict Conflict and peace: guerra batalla ejército paz soldado conflicto
science Science: ciencia investigación teoría método prueba resultado energía materia
"""
STARTERS = ("family", "body", "days", "colors", "food")


# Only the optional C.3 learning extension supplies these Spanish senses.
# A membership is per sense. The original C catalogue must stand on its own.
REFILLS = """
friends: amistad beso solidaridad
body: hombro lágrima
personality: agradable.a sensible.a curiosidad conducta
house: escalera
objects: vaso
health: bienestar
feelings: curiosidad lágrima
frequency: mensual.a
nature: paisaje cerro semilla
sky: nube
weather: nube
city: monumento galería arquitectura
places: galería monumento
travel: paisaje aldea
school: evaluación ensayo
study: aprendizaje concentrar.v preparación ensayo
work: productivo.a colega asistente.n2 fabricar.v mantenimiento profesión exitoso.a
jobs: embajador teniente actriz vendedor asistente.n2 profesión
plan: preparación evaluación duración aprobación recomendación
problems: defecto
money: préstamo ganancia financiar.v fraude
shop: vendedor
messages: urgente.a breve.a
relationships: ceremonia
senses: oler.v suave.a
change: modificación reducción
film: documental actriz
books: ensayo introducción misterio
news: periodismo documental
digital: actualización
publish: actualizar.v
sports: arco
instructions: apagar.v
government: embajador decreto
law: fraude decreto
history: emperador liberación
conflict: teniente
science: célula observación clasificación promedio profundidad
"""


def _sense(language, token):
    word, _, tag = token.partition(".")
    pos = {"": "noun", "n2": "noun", "v": "verb", "a": "adj", "d": "adv"}[tag]
    return make_word_id(language, word, None, pos + (".2" if tag == "n2" else ".1"))


@lru_cache(maxsize=8)
def topics(language, *, include_refills=False):
    if language != "es":
        return {}
    result = {"common": ("Most common words", [], [])}
    for line in SPANISH.strip().splitlines():
        if ":" not in line:
            path = line.split("/")
            continue
        label, words = line.split(":")
        key, title = label.split(" ", 1)
        ids = [_sense(language, token) for token in words.split()]
        result[key] = (title, path, ids)
    if include_refills:
        for line in REFILLS.strip().splitlines():
            key, tokens = line.split(":")
            ids = result[key][2]
            for token in tokens.split():
                uid = _sense(language, token)
                if uid in ids:
                    raise ValueError(f"Duplicate topic reference {key}: {token}")
                ids.append(uid)
    return result


async def released(session, language):
    return bool(
        await session.scalar(
            select(Vocabulary.id)
            .where(
                Vocabulary.language_code == language, Vocabulary.source.has_key("ta35")
            )
            .limit(1)
        )
    )


async def available(session, language, min_rank=1):
    return list(
        await session.scalars(
            select(Vocabulary.id)
            .where(
                Vocabulary.language_code == language,
                Vocabulary.source["ta35"].astext == "active",
                Vocabulary.frequency_rank >= min_rank,
            )
            .order_by(Vocabulary.frequency_rank, Vocabulary.id)
        )
    )


async def active_ids(session, ids):
    return set(
        await session.scalars(
            select(Vocabulary.id).where(
                Vocabulary.id.in_(ids), Vocabulary.source["ta35"].astext == "active"
            )
        )
    )
