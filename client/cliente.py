import json
import socket

TIEMPO_CONEXION = 5
TIEMPO_RESPUESTA = 30

TABLAS_INSERT = [
    "paises",
    "ciudades",
    "localizaciones",
    "departamentos",
    "cargos",
    "empleados",
]

TABLAS_SELECT = TABLAS_INSERT + ["historico"]

LLAVES = {
    "paises": "pais_ID",
    "ciudades": "ciud_ID",
    "localizaciones": "localiz_ID",
    "departamentos": "dpto_ID",
    "cargos": "cargo_ID",
    "empleados": "empl_ID",
}


class ErrorConexion(Exception):
    pass


class OperacionCancelada(Exception):
    pass


class Conexion:
    def __init__(self, ip: str, puerto: int) -> None:
        self.sock = socket.create_connection((ip, puerto), timeout=TIEMPO_CONEXION)
        self.sock.settimeout(TIEMPO_RESPUESTA)
        self.lectura = self.sock.makefile("r", encoding="utf-8")

    def enviar(self, peticion: dict) -> dict:
        mensaje = json.dumps(peticion, ensure_ascii=False) + "\n"
        try:
            self.sock.sendall(mensaje.encode("utf-8"))
            linea = self.lectura.readline()
        except socket.timeout:
            raise ErrorConexion(f"El servidor no respondió en {TIEMPO_RESPUESTA} segundos.")
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            raise ErrorConexion("Se perdió la conexión con el servidor.")
        if not linea:
            raise ErrorConexion("El servidor cerró la conexión.")
        try:
            return json.loads(linea)
        except json.JSONDecodeError:
            return {"ok": False, "error": "El servidor envió una respuesta que no es JSON válido."}

    def cerrar(self) -> None:
        try:
            self.lectura.close()
            self.sock.close()
        except OSError:
            pass


def imprimir_tabla(filas: list[dict]) -> None:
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


def mostrar_respuesta(respuesta: dict) -> None:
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


def registros(conexion: Conexion, tabla: str) -> dict:
    respuesta = conexion.enviar({"op": "SELECT", "tabla": tabla, "datos": {}})
    if not respuesta.get("ok"):
        raise OperacionCancelada(f"No se pudo consultar {tabla}: {respuesta.get('error', 'error desconocido')}")
    llave = LLAVES[tabla]
    return {fila[llave]: fila for fila in respuesta.get("filas", [])}


def pedir_id(conexion: Conexion, etiqueta: str, tabla: str, obligatorio: bool = True) -> int | None:
    existentes = registros(conexion, tabla)
    if not existentes:
        raise OperacionCancelada(f"No hay registros en {tabla}. Cree uno primero.")
    while True:
        valor = pedir_entero(etiqueta, obligatorio)
        if valor is None or valor in existentes:
            return valor
        disponibles = ", ".join(str(i) for i in sorted(existentes))
        print(f"  No existe ese ID en {tabla}. IDs disponibles: {disponibles}")


def capturar_insert(conexion: Conexion) -> dict | None:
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
        datos["dpto_localiz_ID"] = pedir_id(conexion, "ID de localización (dpto_localiz_ID)", "localizaciones")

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


def conectar(ip: str, puerto: int) -> Conexion | None:
    try:
        return Conexion(ip, puerto)
    except ConnectionRefusedError:
        print(f"\n[ERROR] No se pudo conectar a {ip}:{puerto}. Verifique que server/servidor.py esté encendido.")
    except socket.timeout:
        print(f"\n[ERROR] {ip}:{puerto} no respondió en {TIEMPO_CONEXION} segundos. Revise la IP y el firewall.")
    except socket.gaierror:
        print(f"\n[ERROR] La dirección '{ip}' no es válida.")
    except OSError as error:
        print(f"\n[ERROR] No se pudo conectar a {ip}:{puerto}: {error}")
    return None


def menu(conexion: Conexion) -> None:
    while True:
        print("\n--- MENÚ DE OPERACIONES ---")
        print("1. INSERT (crear registro)")
        print("2. SELECT (consultar)")
        print("3. UPDATE (actualizar empleado)")
        print("4. DELETE (retirar empleado a histórico)")
        print("5. Salir")

        opcion = input("Elija una opción: ").strip()

        try:
            if opcion == "1":
                peticion = capturar_insert(conexion)
            elif opcion == "2":
                peticion = capturar_select()
            elif opcion == "3":
                peticion = capturar_update()
            elif opcion == "4":
                peticion = capturar_delete()
            elif opcion == "5":
                print("Desconectando...")
                return
            else:
                print("Opción no válida.")
                continue
        except OperacionCancelada as motivo:
            print(f"\n[CANCELADO] {motivo}")
            continue

        if peticion:
            mostrar_respuesta(conexion.enviar(peticion))


def main() -> None:
    print("=== Cliente Socket RRHH ===")
    conexion = None
    try:
        ip = input("IP del servidor [127.0.0.1]: ").strip() or "127.0.0.1"
        puerto = pedir_entero("Puerto del servidor [5000]", obligatorio=False) or 5000
        if not 1 <= puerto <= 65535:
            print("\n[ERROR] El puerto debe estar entre 1 y 65535.")
            return
        conexion = conectar(ip, puerto)
        if conexion is None:
            return
        print(f"\nConectado a {ip}:{puerto}")
        menu(conexion)
    except ErrorConexion as error:
        print(f"\n[ERROR] {error} Vuelva a ejecutar el cliente cuando el servidor esté disponible.")
    except (KeyboardInterrupt, EOFError):
        print("\nCliente cerrado por el usuario.")
    finally:
        if conexion is not None:
            conexion.cerrar()


if __name__ == "__main__":
    main()
