import machine
import time
import struct
import network
import socket
import json
import os

from nrf24l01 import NRF24L01

print("======================================")
print(" ESTACION BASE - RECEPTOR RX")
print("======================================")

# ==========================================
# 1. CONFIGURACION GENERAL
# ==========================================

CANAL = 76
POTENCIA = 2
VELOCIDAD_RF = 0
PAYLOAD = 20
DIRECCION = b"TELE1"

INTERVALO_IMPRESION = 1000
TIMEOUT_RADIO = 2000

SSID = "Buggy_Telemetria"
PASSWORD = "12345678"

# ==========================================
# 2. CONFIGURACION NRF24L01
# ==========================================

spi = machine.SPI(
    0,
    baudrate=4000000,
    polarity=0,
    phase=0,
    sck=machine.Pin(18),
    mosi=machine.Pin(19),
    miso=machine.Pin(16)
)

csn = machine.Pin(17, machine.Pin.OUT, value=1)
ce = machine.Pin(15, machine.Pin.OUT, value=0)

nrf = NRF24L01(
    spi,
    csn,
    ce,
    payload_size=PAYLOAD
)

nrf.set_channel(CANAL)

# Potencia -6 dBm y velocidad 1 Mbps
nrf.set_power_speed(POTENCIA, VELOCIDAD_RF)

nrf.open_rx_pipe(0, DIRECCION)
nrf.start_listening()

print("\n--- NRF24L01 CONFIGURADO ---")
print("Canal:", CANAL)
print("Frecuencia:", 2400 + CANAL, "MHz")
print("Potencia nominal: -6 dBm")
print("Payload:", PAYLOAD, "bytes")
print("Direccion:", DIRECCION)

# ==========================================
# 3. CONFIGURACION WIFI
# ==========================================

sta = network.WLAN(network.STA_IF)
sta.active(False)

ap = network.WLAN(network.AP_IF)

ap.config(
    essid=SSID,
    password=PASSWORD,
    channel=1
)

ap.active(True)

while not ap.active():
    time.sleep_ms(100)

print("\n--- RED WIFI ACTIVA ---")
print("SSID:", SSID)
print("IP:", ap.ifconfig()[0])
print("Canal WiFi:", ap.config("channel"))

# ==========================================
# 4. SERVIDOR HTTP
# ==========================================

servidor = socket.socket()

servidor.setsockopt(
    socket.SOL_SOCKET,
    socket.SO_REUSEADDR,
    1
)

servidor.bind(("", 80))
servidor.listen(3)
servidor.settimeout(0.005)

print("Servidor HTTP iniciado")

# ==========================================
# 5. VARIABLES DE TELEMETRIA
# ==========================================

telemetria = {
    "dist": 0.0,
    "roll": 0.0,
    "pitch": 0.0,
    "yaw": 0.0,

    "t1": -127.0,
    "t2": -127.0,
    "t3": -127.0,

    "rpm": 0,
    "vel": 0.0,
    "ir": 1,

    "paquetes": 0,
    "pps": 0.0,
    "conectado": False,
    "edad_ms": -1
}

contador = 0
errores = 0
contador_anterior = 0

ultimo_paquete = None
ultima_impresion = time.ticks_ms()

# ==========================================
# 6. RECEPCION NRF24L01
# ==========================================

def recibir_radio():

    global contador
    global errores
    global ultimo_paquete

    while nrf.any():

        try:

            payload = nrf.recv()

            if len(payload) != PAYLOAD:

                errores += 1
                continue

            datos = struct.unpack("<10h", payload)

            # Ultrasonido
            telemetria["dist"] = float(datos[0])

            # MPU6050
            telemetria["roll"] = float(datos[1])
            telemetria["pitch"] = float(datos[2])
            telemetria["yaw"] = float(datos[3])

            # Temperaturas
            telemetria["t1"] = datos[4] / 10.0
            telemetria["t2"] = datos[5] / 10.0
            telemetria["t3"] = datos[6] / 10.0

            # Sensor Hall
            telemetria["rpm"] = datos[7]
            telemetria["vel"] = datos[8] / 10.0

            # Infrarrojo
            telemetria["ir"] = datos[9]

            # Actualizar contador
            contador += 1

            ultimo_paquete = time.ticks_ms()

            telemetria["paquetes"] = contador
            telemetria["conectado"] = True
            telemetria["edad_ms"] = 0

        except Exception as e:

            errores += 1
            print("Error RX:", e)

# ==========================================
# 7. ESTADO DEL ENLACE
# ==========================================

def actualizar_estado():

    if ultimo_paquete is None:

        telemetria["conectado"] = False
        telemetria["edad_ms"] = -1

    else:

        edad = time.ticks_diff(
            time.ticks_ms(),
            ultimo_paquete
        )

        telemetria["edad_ms"] = edad

        telemetria["conectado"] = (
            edad < TIMEOUT_RADIO
        )

# ==========================================
# 8. MOSTRAR TEMPERATURAS
# ==========================================

def mostrar_temperatura(nombre, valor):

    if valor == -127.0:

        print(nombre, ": SIN LECTURA")

    else:

        print(nombre, ":", valor, "C")

# ==========================================
# 9. MOSTRAR DATOS EN THONNY
# ==========================================

def imprimir_telemetria():

    print("\n======================================")

    if telemetria["conectado"]:

        print(" ESTADO: TELEMETRIA RECIBIDA")

    else:

        print(" ESTADO: SIN ENLACE NRF24L01")

    print("======================================")

    print("Paquetes recibidos:", contador)

    print("Paquetes por segundo:",
          telemetria["pps"])

    print("Errores de procesamiento:", errores)

    print("Edad del dato:",
          telemetria["edad_ms"], "ms")

    print("--------------------------------------")
    print("HC-SR04")

    print("Distancia:",
          telemetria["dist"], "cm")

    print("--------------------------------------")
    print("MPU6050")

    print("Roll:", telemetria["roll"], "grados")
    print("Pitch:", telemetria["pitch"], "grados")
    print("Yaw:", telemetria["yaw"], "grados")

    print("--------------------------------------")
    print("DS18B20")

    mostrar_temperatura("T1", telemetria["t1"])
    mostrar_temperatura("T2", telemetria["t2"])
    mostrar_temperatura("T3", telemetria["t3"])

    print("--------------------------------------")
    print("KY-003")

    print("RPM:", telemetria["rpm"])

    print("Velocidad:",
          telemetria["vel"], "km/h")

    print("--------------------------------------")
    print("INFRARROJO")

    print("Estado:", telemetria["ir"])

    print("======================================")

# ==========================================
# 10. RESPUESTA HTTP
# ==========================================

def responder(
    conn,
    cuerpo,
    tipo,
    estado="200 OK"
):

    if isinstance(cuerpo, str):

        cuerpo = cuerpo.encode("utf-8")

    encabezado = (
        "HTTP/1.1 " + estado + "\r\n"
        "Content-Type: " + tipo + "\r\n"
        "Content-Length: " +
        str(len(cuerpo)) + "\r\n"
        "Cache-Control: no-store\r\n"
        "Connection: close\r\n\r\n"
    )

    conn.sendall(encabezado.encode("utf-8"))

    if cuerpo:

        conn.sendall(cuerpo)

# ==========================================
# 11. ENVIAR INDEX.HTML
# ==========================================

def enviar_html(conn):

    try:

        tamano = os.stat("index.html")[6]

    except OSError:

        responder(
            conn,
            "<h1>No se encontro index.html</h1>",
            "text/html; charset=utf-8",
            "404 Not Found"
        )

        return

    encabezado = (
        "HTTP/1.1 200 OK\r\n"
        "Content-Type: text/html; charset=utf-8\r\n"
        "Content-Length: " + str(tamano) + "\r\n"
        "Connection: close\r\n\r\n"
    )

    conn.sendall(encabezado.encode("utf-8"))

    with open("index.html", "rb") as archivo:

        while True:

            bloque = archivo.read(1024)

            if not bloque:

                break

            conn.sendall(bloque)

            # Continuar recibiendo paquetes
            # mientras se envia el HTML

            recibir_radio()

# ==========================================
# 12. ATENDER SOLICITUDES HTTP
# ==========================================

def atender_http():

    try:

        conn, addr = servidor.accept()

    except OSError:

        return

    try:

        conn.settimeout(0.1)

        request = b""
        inicio = time.ticks_ms()

        while b"\r\n\r\n" not in request:

            if time.ticks_diff(
                time.ticks_ms(), inicio
            ) >= 150:

                return

            bloque = conn.recv(1024)

            if not bloque:

                return

            request += bloque

            if len(request) > 4096:

                return

            recibir_radio()

        primera_linea = request.split(
            b"\r\n", 1
        )[0]

        partes = primera_linea.split()

        if len(partes) < 2:

            return

        ruta = partes[1].split(b"?", 1)[0]

        # Enviar datos JSON

        if ruta == b"/datos":

            recibir_radio()
            actualizar_estado()

            responder(
                conn,
                json.dumps(telemetria),
                "application/json"
            )

        # Pagina principal

        elif ruta in (b"/", b"/index.html"):

            enviar_html(conn)

        # Favicon

        elif ruta == b"/favicon.ico":

            conn.sendall(
                b"HTTP/1.1 204 No Content\r\n"
                b"Connection: close\r\n\r\n"
            )

        # Ruta desconocida

        else:

            responder(
                conn,
                "Ruta no encontrada",
                "text/plain",
                "404 Not Found"
            )

    except OSError as e:

        if e.args and e.args[0] not in (
            104, 110, 32, 11
        ):

            print("Error HTTP:", e)

    except Exception as e:

        print("Error servidor:", e)

    finally:

        try:

            conn.close()

        except Exception:

            pass

# ==========================================
# 13. BUCLE PRINCIPAL
# ==========================================

print("\n======================================")
print(" ESTACION RECEPTORA LISTA")
print("======================================")

print("Esperando telemetria...")
print("Pagina: http://192.168.4.1/")
print("JSON: http://192.168.4.1/datos")

while True:

    # Recibir paquetes

    recibir_radio()

    # Actualizar estado del enlace

    actualizar_estado()

    # Mostrar datos cada segundo

    ahora = time.ticks_ms()

    transcurrido = time.ticks_diff(
        ahora,
        ultima_impresion
    )

    if transcurrido >= INTERVALO_IMPRESION:

        diferencia = contador - contador_anterior

        telemetria["pps"] = round(
            diferencia * 1000 / transcurrido,
            2
        )

        contador_anterior = contador

        imprimir_telemetria()

        ultima_impresion = ahora

    # Atender solicitudes web

    atender_http()

    # Volver a comprobar la radio

    recibir_radio()

    time.sleep_ms(1)
