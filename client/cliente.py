import json
import socket

TABLAS_INSERT = [
    "paises",
    "ciudades",
    "localizaciones",
    "departamentos",
    "cargos",
    "empleados",
]

TABLAS_SELECT = TABLAS_INSERT + ["historico"]


def imprimir_tabla(filas: list[dict]) -> None:
    """Muestra una lista de diccionarios en formato de tabla en consola."""
    if not filas:
        print("(Sin registros para mostrar)")
        return

    columnas = list(filas[0].keys())
    anchos = {
        col: max(len(str(col)), *(len(str(f.get(col, ""))) for f in filas))
        for col in columnas
    }

    separador = "+-" + "-+-".join("-" * anchos[c] for c in columnas) + "-+"
    encabezado = "| " + " | ".join(str(c).ljust(anchos[c]) for c in columnas) + " |"

    print(separador)
    print(encabezado)
    print(separador)
    for fila in filas:
        linea = "| " + " | ".join(str(fila.get(c, "")).ljust(anchos[c]) for c in columnas) + " |"
        print(linea)
    print(separador)


def enviar_peticion(sock: socket.socket, archivo_lectura, peticion: dict) -> None:
    """Envía un JSON terminado en salto de línea y muestra la respuesta."""
    mensaje_json = json.dumps(peticion, ensure_ascii=False) + "\n"
    sock.sendall(mensaje_json.encode("utf-8"))

    linea_respuesta = archivo_lectura.readline()
    if not linea_respuesta:
        print("\n[ERROR] El servidor cerró la conexión.")
        return

    respuesta = json.loads(linea_respuesta)
    print()
    if respuesta.get("ok"):
        print(f"[OK] {respuesta.get('mensaje', 'Operación exitosa')}")
        filas = respuesta.get("filas", [])
        imprimir_tabla(filas)
    else:
        print(f"[ERROR] {respuesta.get('error', 'Error desconocido')}")


def pedir_texto(etiqueta: str, obligatorio: bool = True) -> str | None:
    valor = input(f"  {etiqueta}: ").strip()
    if not valor and not obligatorio:
        return None
    while obligatorio and not valor:
        print("  Este campo es obligatorio.")
        valor = input(f"  {etiqueta}: ").strip()
    return valor


def pedir_entero(etiqueta: str, obligatorio: bool = True) -> int | None:
    while True:
        valor = input(f"  {etiqueta}: ").strip()
        if not valor and not obligatorio:
            return None
        try:
            return int(valor)
        except ValueError:
            print("  Ingrese un número entero válido.")


def capturar_insert() -> dict | None:
    print("\nTablas disponibles para INSERT:")
    for i, t in enumerate(TABLAS_INSERT, 1):
        print(f"  {i}. {t}")
    opcion = pedir_entero("Seleccione el número de tabla")
    if not opcion or opcion < 1 or opcion > len(TABLAS_INSERT):
        print("Opción inválida.")
        return None

    tabla = TABLAS_INSERT[opcion - 1]
    datos = {}

    print(f"\nIngrese los datos para '{tabla}' (sin ID):")
    if tabla == "paises":
        datos["pais_nombre"] = pedir_texto("Nombre del país (pais_nombre)")

    elif tabla == "ciudades":
        datos["ciud_pais_ID"] = pedir_entero("ID del país (ciud_pais_ID)")
        datos["ciud_nombre"] = pedir_texto("Nombre de la ciudad (ciud_nombre)")

    elif tabla == "localizaciones":
        datos["localiz_ciudad_ID"] = pedir_entero("ID de la ciudad (localiz_ciudad_ID)")
        datos["localiz_direccion"] = pedir_texto("Dirección (localiz_direccion)")

    elif tabla == "departamentos":
        datos["dpto_nombre"] = pedir_texto("Nombre del departamento (dpto_nombre)")
        localiz = pedir_entero("ID de localización (dpto_localiz_ID, Enter si no aplica)", obligatorio=False)
        if localiz is not None:
            datos["dpto_localiz_ID"] = localiz

    elif tabla == "cargos":
        datos["cargo_nombre"] = pedir_texto("Nombre del cargo (cargo_nombre)")
        datos["cargo_sueldo_minimo"] = pedir_texto("Sueldo mínimo, ej. 2000000.00 (cargo_sueldo_minimo)")
        datos["cargo_sueldo_maximo"] = pedir_texto("Sueldo máximo, ej. 5000000.00 (cargo_sueldo_maximo)")

    elif tabla == "empleados":
        datos["empl_primer_nombre"] = pedir_texto("Primer nombre (empl_primer_nombre)")
        segundo = pedir_texto("Segundo nombre (opcional)", obligatorio=False)
        if segundo:
            datos["empl_segundo_nombre"] = segundo
        datos["empl_email"] = pedir_texto("Email (empl_email)")
        datos["empl_fecha_nac"] = pedir_texto("Fecha de nacimiento YYYY-MM-DD (empl_fecha_nac)")
        datos["empl_sueldo"] = pedir_texto("Sueldo, ej. 4000000.00 (empl_sueldo)")
        comision = pedir_texto("Comisión, ej. 0.00 (opcional)", obligatorio=False)
        if comision:
            datos["empl_comision"] = comision
        datos["empl_cargo_ID"] = pedir_entero("ID del cargo (empl_cargo_ID)")
        datos["empl_dpto_ID"] = pedir_entero("ID del departamento (empl_dpto_ID)")
        gerente = pedir_entero("ID del gerente (empl_gerente_ID, Enter si es NULL)", obligatorio=False)
        if gerente is not None:
            datos["empl_gerente_ID"] = gerente
        direccion = pedir_texto("Dirección (empl_direccion, opcional)", obligatorio=False)
        if direccion:
            datos["empl_direccion"] = direccion
        ciudad_id = pedir_entero("ID de ciudad (empl_ciudad_ID, opcional)", obligatorio=False)
        if ciudad_id is not None:
            datos["empl_ciudad_ID"] = ciudad_id

    return {"op": "INSERT", "tabla": tabla, "datos": datos}


def capturar_select() -> dict | None:
    print("\nTablas disponibles para SELECT:")
    for i, t in enumerate(TABLAS_SELECT, 1):
        print(f"  {i}. {t}")
    opcion = pedir_entero("Seleccione el número de tabla")
    if not opcion or opcion < 1 or opcion > len(TABLAS_SELECT):
        print("Opción inválida.")
        return None

    tabla = TABLAS_SELECT[opcion - 1]
    datos = {}
    if tabla == "empleados":
        empl_id = pedir_entero("ID del empleado (Enter para consultar toda la tabla)", obligatorio=False)
        if empl_id is not None:
            datos["empl_ID"] = empl_id

    return {"op": "SELECT", "tabla": tabla, "datos": datos}


def capturar_update() -> dict | None:
    print("\nActualizar empleado (UPDATE):")
    empl_id = pedir_entero("ID del empleado a actualizar (empl_ID)")
    datos = {"empl_ID": empl_id}

    print("Deje vacío (Enter) los campos que NO desea modificar:")
    direccion = pedir_texto("Nueva dirección (empl_direccion)", obligatorio=False)
    if direccion is not None:
        datos["empl_direccion"] = direccion

    ciudad_id = pedir_entero("Nuevo ID de ciudad (empl_ciudad_ID)", obligatorio=False)
    if ciudad_id is not None:
        datos["empl_ciudad_ID"] = ciudad_id

    sueldo = pedir_texto("Nuevo sueldo, ej. 4500000.00 (empl_sueldo)", obligatorio=False)
    if sueldo is not None:
        datos["empl_sueldo"] = sueldo

    email = pedir_texto("Nuevo email (empl_email)", obligatorio=False)
    if email is not None:
        datos["empl_email"] = email

    cargo_id = pedir_entero("Nuevo ID de cargo (empl_cargo_ID)", obligatorio=False)
    if cargo_id is not None:
        datos["empl_cargo_ID"] = cargo_id

    dpto_id = pedir_entero("Nuevo ID de departamento (empl_dpto_ID)", obligatorio=False)
    if dpto_id is not None:
        datos["empl_dpto_ID"] = dpto_id

    if len(datos) == 1:
        print("No se ingresó ningún campo para actualizar.")
        return None

    return {"op": "UPDATE", "tabla": "empleados", "datos": datos}


def capturar_delete() -> dict:
    print("\nRetirar empleado (DELETE -> marca empl_borrado=1 e inserta en historico):")
    empl_id = pedir_entero("ID del empleado a retirar (empl_ID)")
    return {"op": "DELETE", "tabla": "empleados", "datos": {"empl_ID": empl_id}}


def main() -> None:
    print("=== Cliente Socket RRHH ===")
    ip = input("IP del servidor [127.0.0.1]: ").strip() or "127.0.0.1"
    puerto = pedir_entero("Puerto del servidor [5000]", obligatorio=False) or 5000

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.connect((ip, puerto))
            archivo_lectura = sock.makefile("r", encoding="utf-8")
            print(f"\nConectado a {ip}:{puerto}")

            while True:
                print("\n--- MENÚ DE OPERACIONES ---")
                print("1. INSERT (crear registro)")
                print("2. SELECT (consultar)")
                print("3. UPDATE (actualizar empleado)")
                print("4. DELETE (retirar empleado a histórico)")
                print("5. Salir")

                opcion = input("Elija una opción: ").strip()

                if opcion == "1":
                    peticion = capturar_insert()
                elif opcion == "2":
                    peticion = capturar_select()
                elif opcion == "3":
                    peticion = capturar_update()
                elif opcion == "4":
                    peticion = capturar_delete()
                elif opcion == "5":
                    print("Desconectando...")
                    break
                else:
                    print("Opción no válida.")
                    continue

                if peticion:
                    enviar_peticion(sock, archivo_lectura, peticion)

    except ConnectionRefusedError:
        print(f"\n[ERROR] No se pudo conectar a {ip}:{puerto}. Verifique que server/servidor.py esté encendido.")
    except KeyboardInterrupt:
        print("\nCliente cerrado por el usuario.")


if __name__ == "__main__":
    main()
