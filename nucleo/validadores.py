# Copyright 2026 Tamborconpatas (Creador Original)
# Este archivo forma parte del proyecto "Transcriptor de clases (ClaseAIdia)".
# Este software se rige por la Licencia Apache v2.0 sujeta a las condiciones de la "Commons Clause" v1.0.
# Uso comercial restringido para terceros por la Commons Clause v1.0; el titular conserva todos sus derechos.
# Términos completos en el archivo LICENSE de la raíz.

import re
from statistics import median


def normalizar_rut(rut: str) -> str:
    """Forma canónica para guardar y buscar: sin puntos ni espacios, DV en mayúscula."""
    return re.sub(r"[.\s]", "", rut or "").upper()


def validar_rut(rut: str) -> bool:
    """Valida el dígito verificador de un RUT chileno (ej. '12345678-5' o '12.345.678-5')."""
    rut_limpio = normalizar_rut(rut)
    if not re.fullmatch(r"\d{7,8}-[0-9K]", rut_limpio):
        return False

    numero, dv_informado = rut_limpio.split("-")

    suma = 0
    multiplicador = 2
    for digito in reversed(numero):
        suma += int(digito) * multiplicador
        multiplicador = multiplicador + 1 if multiplicador < 7 else 2

    resto = 11 - (suma % 11)
    dv_esperado = {11: "0", 10: "K"}.get(resto, str(resto))

    return dv_informado == dv_esperado


# Alumnos de 7° básico a 4° medio: el más mayor en edad escolar nació a principios de 2008 y su RUT ronda los 22,4 millones (con un estudiante que cumple 18
# en diciembre de 2026 el RUT era de 22,8 millones, y los nacidos antes de él lo tienen más bajo); los demás tienen RUT más altos, y con los años solo suben.
# Más abajo, o con todos los dígitos iguales o en secuencia (12.345.678-5 tiene dígito verificador válido y es el RUT falso clásico), no es de un alumno
# que se una solo. Quien tenga un RUT menor (repitió cursos, estudia siendo mayor) lo agrega el UTP desde «Alumnos» del curso, que no mira este mínimo.
# No se puede saber si el RUT existe sin consultar al Registro Civil.
RUT_MINIMO_ALUMNO = 22_400_000
# Dentro de un curso los alumnos son de edades parecidas, así que sus RUT también: quien se une con uno muy lejos de lo habitual del curso (24 o 25 millones
# en un curso de 23,0 a 23,9) probablemente lo escribió mal. Se compara con la mediana (no se deja torcer por un alumno agregado con un RUT raro) y solo
# cuando el curso ya tiene alumnos suficientes para que la comparación diga algo.
# shortcut: tolerancia fija de medio millón de RUT (≈ un año de nacimiento a cada lado); si un curso real queda fuera, subirla o pedir al UTP que lo agregue.
RUT_TOLERANCIA_EN_EL_CURSO = 500_000
ALUMNOS_PARA_COMPARAR_CON_EL_CURSO = 5


def _numero_de_rut(rut: str) -> int:
    return int(normalizar_rut(rut).split("-")[0])


def rut_con_forma_de_alumno(rut: str) -> bool:
    """Válido y que no sea un RUT falso clásico; sin mirar el mínimo (eso lo decide quién lo agrega: el alumno solo, o el UTP)."""
    cuerpo = normalizar_rut(rut).split("-")[0]
    return validar_rut(rut) and len(set(cuerpo)) > 1 and cuerpo not in ("12345678", "87654321")


def rut_de_alumno_plausible(rut: str) -> bool:
    """Con forma de alumno y no menor al mínimo: lo que se pide a quien se une solo con el código del curso."""
    return rut_con_forma_de_alumno(rut) and _numero_de_rut(rut) >= RUT_MINIMO_ALUMNO


def rut_encaja_con_el_curso(rut: str, ruts_del_curso: list[str]) -> bool:
    """Falso si el RUT se aleja de lo habitual en ese curso (la mediana de los que ya están); verdadero si el curso aún tiene pocos alumnos."""
    if len(ruts_del_curso) < ALUMNOS_PARA_COMPARAR_CON_EL_CURSO:
        return True
    return abs(_numero_de_rut(rut) - median(_numero_de_rut(r) for r in ruts_del_curso)) <= RUT_TOLERANCIA_EN_EL_CURSO
