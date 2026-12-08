import mysql.connector

from base_datos import conectar


class ErrorPeticion(Exception):
    pass


TABLAS = {
    "paises": ("pais_ID", ["pais_nombre"]),
    "ciudades": ("ciud_ID", ["ciud_nombre", "ciud_pais_ID"]),
    "localizaciones": ("localiz_ID", ["localiz_direccion", "localiz_ciudad_ID"]),
    "departamentos": ("dpto_ID", ["dpto_nombre", "dpto_localiz_ID"]),
    "cargos": ("cargo_ID", ["cargo_nombre", "cargo_sueldo_minimo", "cargo_sueldo_maximo"]),
    "empleados": (
        "empl_ID",
        [
            "empl_primer_nombre",
            "empl_segundo_nombre",
            "empl_email",
            "empl_fecha_nac",
            "empl_sueldo",
            "empl_comision",
            "empl_cargo_ID",
            "empl_gerente_ID",
            "empl_dpto_ID",
            "empl_direccion",
            "empl_ciudad_ID",
        ],
    ),
    "historico": ("emphist_ID", []),
}

CONSULTA_EMPLEADOS = """
SELECT e.empl_ID, e.empl_primer_nombre, e.empl_segundo_nombre, e.empl_email,
       e.empl_fecha_nac, e.empl_sueldo, e.empl_comision,
       c.cargo_nombre AS cargo, d.dpto_nombre AS departamento,
       e.empl_gerente_ID, e.empl_direccion, ci.ciud_nombre AS ciudad,
       p.pais_nombre AS pais, e.empl_borrado, e.empl_fecha_retiro
  FROM empleados e
  JOIN cargos c        ON c.cargo_ID = e.empl_cargo_ID
  JOIN departamentos d ON d.dpto_ID = e.empl_dpto_ID
  LEFT JOIN ciudades ci ON ci.ciud_ID = e.empl_ciudad_ID
  LEFT JOIN paises p    ON p.pais_ID = ci.ciud_pais_ID
"""

ERRORES_MYSQL = {
    1062: "Ya existe un registro con ese valor único (por ejemplo, el email)",
    1048: "Falta un campo obligatorio",
    1364: "Falta un campo obligatorio",
    1451: "El registro está siendo usado por otra tabla",
    1452: "Uno de los IDs relacionados no existe",
    3819: "Los datos no cumplen una restricción de la tabla",
}


def tabla_valida(tabla):
    if tabla not in TABLAS:
        raise ErrorPeticion(f"Tabla desconocida: {tabla}")
    return TABLAS[tabla]


def id_empleado(datos):
    try:
        return int(datos["empl_ID"])
    except (KeyError, TypeError, ValueError):
        raise ErrorPeticion("Debe enviar empl_ID numérico")


def columnas_enviadas(tabla, datos, ignorar=()):
    _, permitidas = tabla_valida(tabla)
    extras = [c for c in datos if c not in permitidas and c not in ignorar]
    if extras:
        raise ErrorPeticion(f"Columnas no permitidas en {tabla}: {', '.join(extras)}")
    columnas = [c for c in permitidas if c in datos]
    if not columnas:
        raise ErrorPeticion("No se enviaron columnas")
    return columnas


def buscar_empleado(cur, empl_id):
    cur.execute(CONSULTA_EMPLEADOS + " WHERE e.empl_ID = %s", (empl_id,))
    fila = cur.fetchone()
    if fila is None:
        raise ErrorPeticion(f"El empleado {empl_id} no existe")
    return fila


def insertar(cur, tabla, datos):
    if tabla == "historico":
        raise ErrorPeticion("El histórico solo se llena al retirar un empleado")
    llave, _ = tabla_valida(tabla)
    columnas = columnas_enviadas(tabla, datos)
    marcadores = ", ".join(["%s"] * len(columnas))
    cur.execute(
        f"INSERT INTO {tabla} ({', '.join(columnas)}) VALUES ({marcadores})",
        [datos[c] for c in columnas],
    )
    nuevo_id = cur.lastrowid
    if tabla == "empleados":
        fila = buscar_empleado(cur, nuevo_id)
    else:
        cur.execute(f"SELECT * FROM {tabla} WHERE {llave} = %s", (nuevo_id,))
        fila = cur.fetchone()
    return f"Registro {nuevo_id} insertado en {tabla}", [fila]


def consultar(cur, tabla, datos):
    llave, _ = tabla_valida(tabla)
    if tabla == "empleados" and "empl_ID" in datos:
        fila = buscar_empleado(cur, id_empleado(datos))
        estado = "retirado" if fila["empl_borrado"] else "activo"
        return f"Empleado {fila['empl_ID']} ({estado})", [fila]
    if tabla == "empleados":
        cur.execute(CONSULTA_EMPLEADOS + " ORDER BY e.empl_ID")
    else:
        cur.execute(f"SELECT * FROM {tabla} ORDER BY {llave}")
    filas = cur.fetchall()
    return f"{len(filas)} registros en {tabla}", filas


def actualizar(cur, tabla, datos):
    if tabla != "empleados":
        raise ErrorPeticion("UPDATE solo está disponible para empleados")
    empl_id = id_empleado(datos)
    columnas = columnas_enviadas(tabla, datos, ignorar=("empl_ID",))
    cur.execute("SELECT empl_borrado FROM empleados WHERE empl_ID = %s FOR UPDATE", (empl_id,))
    actual = cur.fetchone()
    if actual is None:
        raise ErrorPeticion(f"El empleado {empl_id} no existe")
    if actual["empl_borrado"]:
        raise ErrorPeticion(f"El empleado {empl_id} está retirado y no se puede modificar")
    asignaciones = ", ".join(f"{c} = %s" for c in columnas)
    cur.execute(
        f"UPDATE empleados SET {asignaciones} WHERE empl_ID = %s",
        [datos[c] for c in columnas] + [empl_id],
    )
    return f"Empleado {empl_id} actualizado", [buscar_empleado(cur, empl_id)]


def eliminar(cur, tabla, datos):
    if tabla != "empleados":
        raise ErrorPeticion("DELETE solo está disponible para empleados")
    empl_id = id_empleado(datos)
    cur.execute(
        "SELECT empl_cargo_ID, empl_dpto_ID, empl_borrado FROM empleados WHERE empl_ID = %s FOR UPDATE",
        (empl_id,),
    )
    actual = cur.fetchone()
    if actual is None:
        raise ErrorPeticion(f"El empleado {empl_id} no existe")
    if actual["empl_borrado"]:
        raise ErrorPeticion(f"El empleado {empl_id} ya estaba retirado")
    cur.execute(
        "INSERT INTO historico (emphist_empl_ID, emphist_fecha_retiro, emphist_cargo_ID, emphist_dpto_ID) "
        "VALUES (%s, CURDATE(), %s, %s)",
        (empl_id, actual["empl_cargo_ID"], actual["empl_dpto_ID"]),
    )
    hist_id = cur.lastrowid
    cur.execute(
        "UPDATE empleados SET empl_borrado = 1, empl_fecha_retiro = CURDATE() WHERE empl_ID = %s",
        (empl_id,),
    )
    cur.execute("SELECT * FROM historico WHERE emphist_ID = %s", (hist_id,))
    historico = cur.fetchone()
    return f"Empleado {empl_id} retirado y copiado al histórico", [buscar_empleado(cur, empl_id), historico]


OPERACIONES = {
    "INSERT": insertar,
    "SELECT": consultar,
    "UPDATE": actualizar,
    "DELETE": eliminar,
}


def ejecutar(peticion):
    if not isinstance(peticion, dict):
        raise ErrorPeticion("La petición debe ser un objeto JSON")
    op = str(peticion.get("op", "")).upper()
    if op not in OPERACIONES:
        raise ErrorPeticion(f"Operación desconocida: {op or '(vacía)'}")
    tabla = str(peticion.get("tabla", "")).lower()
    datos = peticion.get("datos") or {}
    if not isinstance(datos, dict):
        raise ErrorPeticion("datos debe ser un objeto JSON")

    try:
        conexion = conectar()
    except mysql.connector.Error:
        raise ErrorPeticion("La base de datos no está disponible. Verifique que el contenedor mysql-rrhh esté encendido")
    try:
        conexion.start_transaction()
        cur = conexion.cursor(dictionary=True)
        mensaje, filas = OPERACIONES[op](cur, tabla, datos)
        conexion.commit()
        return {"ok": True, "mensaje": mensaje, "filas": filas}
    except mysql.connector.Error as error:
        conexion.rollback()
        detalle = ERRORES_MYSQL.get(error.errno, "Error de base de datos")
        raise ErrorPeticion(f"{detalle} ({error.msg})")
    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()
