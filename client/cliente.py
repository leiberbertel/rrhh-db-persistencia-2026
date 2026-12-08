import json
import re
import socket
from datetime import date
from decimal import Decimal, InvalidOperation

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

CAMPOS = {
    "paises": [
        {"col": "pais_nombre", "etiqueta": "Nombre del país", "tipo": "texto", "max": 60, "obligatorio": True},
    ],
    "ciudades": [
        {"col": "ciud_pais_ID", "etiqueta": "ID del país", "tipo": "id", "tabla": "paises", "obligatorio": True},
        {"col": "ciud_nombre", "etiqueta": "Nombre de la ciudad", "tipo": "texto", "max": 60, "obligatorio": True},
    ],
    "localizaciones": [
        {"col": "localiz_ciudad_ID", "etiqueta": "ID de la ciudad", "tipo": "id", "tabla": "ciudades", "obligatorio": True},
        {"col": "localiz_direccion", "etiqueta": "Dirección", "tipo": "texto", "max": 100, "obligatorio": True},
    ],
    "departamentos": [
        {"col": "dpto_nombre", "etiqueta": "Nombre del departamento", "tipo": "texto", "max": 60, "obligatorio": True},
        {"col": "dpto_localiz_ID", "etiqueta": "ID de localización", "tipo": "id", "tabla": "localizaciones", "obligatorio": True},
    ],
    "cargos": [
        {"col": "cargo_nombre", "etiqueta": "Nombre del cargo", "tipo": "texto", "max": 60, "obligatorio": True},
        {"col": "cargo_sueldo_minimo", "etiqueta": "Sueldo mínimo, ej. 2000000.00", "tipo": "decimal", "obligatorio": True},
        {"col": "cargo_sueldo_maximo", "etiqueta": "Sueldo máximo, ej. 5000000.00", "tipo": "decimal", "obligatorio": True},
    ],
    "empleados": [
        {"col": "empl_primer_nombre", "etiqueta": "Primer nombre", "tipo": "texto", "max": 40, "obligatorio": True},
        {"col": "empl_segundo_nombre", "etiqueta": "Segundo nombre", "tipo": "texto", "max": 40},
        {"col": "empl_email", "etiqueta": "Email", "tipo": "email", "obligatorio": True},
        {"col": "empl_fecha_nac", "etiqueta": "Fecha de nacimiento AAAA-MM-DD", "tipo": "fecha", "obligatorio": True},
        {"col": "empl_sueldo", "etiqueta": "Sueldo, ej. 4000000.00", "tipo": "decimal", "obligatorio": True},
        {"col": "empl_comision", "etiqueta": "Comisión, ej. 0.00", "tipo": "decimal"},
        {"col": "empl_cargo_ID", "etiqueta": "ID del cargo", "tipo": "id", "tabla": "cargos", "obligatorio": True},
        {"col": "empl_dpto_ID", "etiqueta": "ID del departamento", "tipo": "id", "tabla": "departamentos", "obligatorio": True},
        {"col": "empl_gerente_ID", "etiqueta": "ID del gerente", "tipo": "id", "tabla": "empleados", "activos": True},
        {"col": "empl_direccion", "etiqueta": "Dirección", "tipo": "texto", "max": 100},
        {"col": "empl_ciudad_ID", "etiqueta": "ID de la ciudad", "tipo": "id", "tabla": "ciudades"},
    ],
}

PATRON_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MAXIMO_DECIMAL = Decimal("99999999.99")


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


def texto(valor) -> str:
    return "" if valor is None else str(valor)


def imprimir_tabla(filas: list[dict]) -> None:
    if not filas:
        print("(Sin registros para mostrar)")
        return

    columnas = list(filas[0].keys())
    anchos = {
        col: max(len(str(col)), *(len(texto(f.get(col))) for f in filas))
        for col in columnas
    }

    separador = "+-" + "-+-".join("-" * anchos[c] for c in columnas) + "-+"
    encabezado = "| " + " | ".join(str(c).ljust(anchos[c]) for c in columnas) + " |"

    print(separador)
    print(encabezado)
    print(separador)
    for fila in filas:
        linea = "| " + " | ".join(texto(fila.get(c)).ljust(anchos[c]) for c in columnas) + " |"
        print(linea)
    print(separador)


def imprimir_registro(fila: dict) -> None:
    ancho = max(len(col) for col in fila)
    linea = "-" * (ancho + 3 + max(len(texto(v)) for v in fila.values()))
    print(linea)
    for col, valor in fila.items():
        print(f"{col.ljust(ancho)} : {texto(valor)}")
    print(linea)


def imprimir_filas(filas: list[dict]) -> None:
    columnas = {tuple(fila.keys()) for fila in filas}
    if len(filas) == 1 or len(columnas) > 1:
        for i, fila in enumerate(filas):
            if i:
                print()
            imprimir_registro(fila)
    else:
        imprimir_tabla(filas)


def mostrar_respuesta(respuesta: dict) -> None:
    print()
    if respuesta.get("ok"):
        print(f"[OK] {respuesta.get('mensaje', 'Operación exitosa')}")
        imprimir_filas(respuesta.get("filas", []))
    else:
        print(f"[ERROR] {respuesta.get('error', 'Error desconocido')}")


def pedir_texto(etiqueta: str, obligatorio: bool = True, maximo: int | None = None) -> str | None:
    while True:
        valor = input(f"  {etiqueta}: ").strip()
        if not valor:
            if not obligatorio:
                return None
            print("  Este campo es obligatorio.")
        elif maximo and len(valor) > maximo:
            print(f"  Máximo {maximo} caracteres.")
        else:
            return valor


def pedir_email(etiqueta: str, obligatorio: bool = True) -> str | None:
    while True:
        valor = pedir_texto(etiqueta, obligatorio, 100)
        if valor is None or PATRON_EMAIL.match(valor):
            return valor
        print("  Ingrese un email válido, ej. nombre@empresa.com")


def pedir_fecha(etiqueta: str, obligatorio: bool = True) -> str | None:
    while True:
        valor = pedir_texto(etiqueta, obligatorio)
        if valor is None:
            return None
        try:
            fecha = date.fromisoformat(valor)
        except ValueError:
            print("  Use el formato AAAA-MM-DD, ej. 1995-04-12")
            continue
        if fecha > date.today():
            print("  La fecha no puede ser futura.")
            continue
        return fecha.isoformat()


def pedir_decimal(etiqueta: str, obligatorio: bool = True) -> str | None:
    while True:
        valor = pedir_texto(etiqueta, obligatorio)
        if valor is None:
            return None
        try:
            numero = Decimal(valor.replace(",", ""))
        except InvalidOperation:
            print("  Ingrese un número, ej. 4000000.00")
            continue
        if not numero.is_finite() or numero < 0 or numero > MAXIMO_DECIMAL:
            print(f"  El valor debe estar entre 0 y {MAXIMO_DECIMAL}.")
            continue
        return f"{numero:.2f}"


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


def pedir_id(
    conexion: Conexion, etiqueta: str, tabla: str, obligatorio: bool = True, activos: bool = False
) -> int | None:
    existentes = registros(conexion, tabla)
    if activos:
        existentes = {i: f for i, f in existentes.items() if not f.get("empl_borrado")}
    if not existentes:
        if not obligatorio:
            print(f"  No hay registros disponibles en {tabla}; se deja vacío.")
            return None
        raise OperacionCancelada(f"No hay registros en {tabla}. Cree uno primero.")
    while True:
        valor = pedir_entero(etiqueta, obligatorio)
        if valor is None or valor in existentes:
            return valor
        disponibles = ", ".join(str(i) for i in sorted(existentes))
        print(f"  No existe ese ID en {tabla}. IDs disponibles: {disponibles}")


def pedir_campo(conexion: Conexion, campo: dict, obligatorio: bool, ayuda: str) -> str | int | None:
    etiqueta = f"{campo['etiqueta']} ({campo['col']}"
    etiqueta += ")" if obligatorio else f", {ayuda})"
    tipo = campo["tipo"]
    if tipo == "texto":
        return pedir_texto(etiqueta, obligatorio, campo.get("max"))
    if tipo == "email":
        return pedir_email(etiqueta, obligatorio)
    if tipo == "fecha":
        return pedir_fecha(etiqueta, obligatorio)
    if tipo == "decimal":
        return pedir_decimal(etiqueta, obligatorio)
    return pedir_id(conexion, etiqueta, campo["tabla"], obligatorio, campo.get("activos", False))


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
    for campo in CAMPOS[tabla]:
        obligatorio = campo.get("obligatorio", False)
        valor = pedir_campo(conexion, campo, obligatorio, "opcional, Enter para omitir")
        if valor is not None:
            datos[campo["col"]] = valor

    if tabla == "cargos" and Decimal(datos["cargo_sueldo_maximo"]) < Decimal(datos["cargo_sueldo_minimo"]):
        raise OperacionCancelada("El sueldo máximo no puede ser menor que el sueldo mínimo.")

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


def elegir_empleado_activo(conexion: Conexion, accion: str) -> int:
    empl_id = pedir_id(conexion, f"ID del empleado a {accion} (empl_ID)", "empleados")
    respuesta = conexion.enviar({"op": "SELECT", "tabla": "empleados", "datos": {"empl_ID": empl_id}})
    if not respuesta.get("ok"):
        raise OperacionCancelada(respuesta.get("error", "No se pudo consultar el empleado."))
    mostrar_respuesta(respuesta)
    if respuesta["filas"][0].get("empl_borrado"):
        raise OperacionCancelada(f"El empleado {empl_id} ya está retirado.")
    return empl_id


def capturar_update(conexion: Conexion) -> dict | None:
    print("\nActualizar empleado (UPDATE):")
    empl_id = elegir_empleado_activo(conexion, "actualizar")
    datos = {"empl_ID": empl_id}

    print("\nDeje vacío (Enter) los campos que NO desea modificar:")
    for campo in CAMPOS["empleados"]:
        valor = pedir_campo(conexion, campo, False, "Enter para no cambiar")
        if campo["col"] == "empl_gerente_ID" and valor == empl_id:
            print("  Un empleado no puede ser su propio gerente; este campo no se cambia.")
            continue
        if valor is not None:
            datos[campo["col"]] = valor

    if len(datos) == 1:
        print("No se ingresó ningún campo para actualizar.")
        return None

    return {"op": "UPDATE", "tabla": "empleados", "datos": datos}


def capturar_delete(conexion: Conexion) -> dict | None:
    print("\nRetirar empleado (DELETE -> marca empl_borrado=1 e inserta en historico):")
    empl_id = elegir_empleado_activo(conexion, "retirar")
    confirmacion = input(f"¿Confirma el retiro del empleado {empl_id}? (s/n): ").strip().lower()
    if confirmacion != "s":
        print("Retiro cancelado.")
        return None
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
                peticion = capturar_update(conexion)
            elif opcion == "4":
                peticion = capturar_delete(conexion)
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
