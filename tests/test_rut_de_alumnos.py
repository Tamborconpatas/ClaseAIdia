# Copyright 2026 Tamborconpatas (Creador Original)
# Este archivo forma parte del proyecto "Transcriptor de clases (ClaseAIdia)".
# Este software se rige por la Licencia Apache v2.0 sujeta a las condiciones de la "Commons Clause" v1.0.
# Uso comercial restringido para terceros por la Commons Clause v1.0; el titular conserva todos sus derechos.
# Términos completos en el archivo LICENSE de la raíz.

"""El RUT de un alumno que se une solo: mínimo de 22,4 millones y parecido al de su curso; el UTP puede agregar a quien no cumpla."""
from nucleo.validadores import RUT_MINIMO_ALUMNO, rut_de_alumno_plausible, rut_encaja_con_el_curso, validar_rut


def rut(numero: int) -> str:
    suma, mult = 0, 2
    for d in reversed(str(numero)):
        suma += int(d) * mult
        mult = mult + 1 if mult < 7 else 2
    resto = 11 - suma % 11
    return f"{numero}-{ {11: '0', 10: 'K'}.get(resto, str(resto)) }"


def test_el_minimo_es_22_4_millones():
    assert RUT_MINIMO_ALUMNO == 22_400_000
    assert rut_de_alumno_plausible(rut(22_400_017)) is True
    assert rut_de_alumno_plausible(rut(22_399_981)) is False
    assert rut_de_alumno_plausible(rut(21_000_001)) is False  # el UTP lo agrega, no se une solo
    assert validar_rut(rut(21_000_001))


def test_un_rut_se_compara_con_la_mediana_del_curso_solo_si_ya_hay_alumnos_suficientes():
    curso = [rut(n) for n in (23_000_017, 23_200_043, 23_450_021, 23_700_031, 23_900_039)]  # de 23,0 a 23,9
    assert rut_encaja_con_el_curso(rut(23_500_011), curso) is True
    assert rut_encaja_con_el_curso(rut(24_500_009), curso) is False  # 24 o 25 millones en adelante: no es de este curso
    assert rut_encaja_con_el_curso(rut(25_000_013), curso) is False
    assert rut_encaja_con_el_curso(rut(22_800_011), curso) is False  # tampoco muy por debajo
    assert rut_encaja_con_el_curso(rut(25_000_013), curso[:4]) is True  # con pocos alumnos no se puede comparar
    # un alumno agregado con un RUT raro no corre la mediana (con un promedio sí la correría)
    assert rut_encaja_con_el_curso(rut(24_500_009), curso + [rut(15_000_001)]) is False


def _curso(cliente, headers_utp, colegio_id, nombre="8A"):
    return cliente.post("/cursos", json={"nombre": nombre, "colegio_id": colegio_id}, headers=headers_utp).json()


def _unirse(cliente, curso, numero, pin="482915"):
    return cliente.post("/cursos/unirse", json={"codigo_invitacion": curso["codigo_invitacion"], "rut": rut(numero), "nombre": "Valentina Rojas", "pin": pin})


def test_un_rut_bajo_el_minimo_no_puede_unirse_solo_y_dice_que_lo_agregue_el_utp(cliente, headers_utp, colegio_id):
    curso = _curso(cliente, headers_utp, colegio_id)
    r = _unirse(cliente, curso, 22_000_021)
    assert r.status_code == 422 and "UTP" in r.json()["detail"]
    assert _unirse(cliente, curso, 22_500_023).status_code == 200


def test_en_un_curso_de_23_a_23_9_nadie_se_une_con_24_o_25_millones(cliente, headers_utp, colegio_id):
    curso = _curso(cliente, headers_utp, colegio_id)
    for n in (23_000_017, 23_200_043, 23_450_021, 23_700_031, 23_900_039):
        assert _unirse(cliente, curso, n, pin="482915").status_code == 200
    for n in (24_100_009, 25_300_011):
        r = _unirse(cliente, curso, n)
        assert r.status_code == 422 and "8A" in r.json()["detail"], n
    assert _unirse(cliente, curso, 23_600_013).status_code == 200


def test_el_utp_agrega_a_un_alumno_con_rut_bajo_y_este_elige_su_pin_con_el_codigo(cliente, headers_utp, colegio_id):
    curso = _curso(cliente, headers_utp, colegio_id)
    bajo = rut(21_000_001)
    r = cliente.post(f"/cursos/{curso['id']}/alumnos", json={"rut": bajo, "nombre": "Mateo Repitente"}, headers=headers_utp)
    assert r.status_code == 201 and r.json()["codigo"]
    codigo = r.json()["codigo"]
    # quedó inscrito, y todavía no puede entrar: no tiene PIN
    assert [a["rut"] for a in cliente.get(f"/cursos/{curso['id']}/alumnos", headers=headers_utp).json()] == [bajo]
    assert cliente.post("/auth/login/alumno", json={"rut": bajo, "pin": "482915"}).status_code == 401
    # elige su PIN con el código de un solo uso, y entra; el código no sirve dos veces
    assert cliente.post("/auth/restablecer-pin", json={"rut": bajo, "codigo": codigo, "pin": "482915"}).status_code == 200
    assert cliente.post("/auth/login/alumno", json={"rut": bajo, "pin": "482915"}).status_code == 200
    assert cliente.post("/auth/restablecer-pin", json={"rut": bajo, "codigo": codigo, "pin": "135790"}).status_code in (401, 403, 404, 422)


def test_agregar_un_alumno_valida_rut_cupo_duplicados_y_rol(cliente, headers_utp, colegio_id):
    curso = _curso(cliente, headers_utp, colegio_id)
    url = f"/cursos/{curso['id']}/alumnos"
    assert cliente.post(url, json={"rut": "21000001-9", "nombre": "Mateo"}, headers=headers_utp).status_code == 422  # dígito verificador malo
    assert cliente.post(url, json={"rut": "11111111-1", "nombre": "Mateo"}, headers=headers_utp).status_code == 422  # RUT falso clásico
    assert cliente.post(url, json={"rut": rut(21_000_001), "nombre": "Mateo"}).status_code == 401  # sin sesión
    assert cliente.post(url, json={"rut": rut(21_000_001), "nombre": "Mateo"}, headers=headers_utp).status_code == 201
    assert cliente.post(url, json={"rut": rut(21_000_001), "nombre": "Mateo"}, headers=headers_utp).status_code == 409  # ya tiene cuenta
    cliente.put(f"/cursos/{curso['id']}/cupo", json={"cupo": 1}, headers=headers_utp)
    assert cliente.post(url, json={"rut": rut(21_000_043), "nombre": "Luz"}, headers=headers_utp).status_code == 409  # curso lleno


def test_un_alumno_agregado_por_el_utp_no_cae_en_los_limites_de_quien_se_une_solo_y_un_profesor_no_puede_agregar(cliente, headers_utp, colegio_id):
    curso = _curso(cliente, headers_utp, colegio_id)
    cliente.post(
        "/usuarios",
        json={"rut": "5126663-3", "nombre": "Ana", "colegio_id": colegio_id, "roles": ["PROFESOR"], "password": "clave-segura-123"},
        headers=headers_utp,
    )
    tok = cliente.post("/auth/login/staff", json={"rut": "5126663-3", "password": "clave-segura-123"}).json()["access_token"]
    r = cliente.post(f"/cursos/{curso['id']}/alumnos", json={"rut": rut(21_000_001), "nombre": "Mateo"}, headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 403
