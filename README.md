# Proyecto Final – Comunicación Digital: sistema de telemetría inalámbrica para un carro RC escala 1:10

**Raspberry Pi Pico 2W + nRF24L01+ · sensores de distancia, inclinación, temperatura, velocidad y obstáculos · interfaz web en tiempo real**

Proyecto académico de la **Universidad Militar Nueva Granada (UMNG)**, Programa de Ingeniería de Telecomunicaciones, Bogotá, Colombia (noviembre de 2026).

**Autores:** Freddy Mauricio Torres, Andrés Franco Pérez y Miguel Plazas.

## Contenido

1. [Descripción](#descripción)
2. [Objetivos](#objetivos)
3. [Arquitectura](#arquitectura)
4. [Hardware y materiales](#hardware-y-materiales)
5. [Protocolos utilizados](#protocolos-utilizados)
6. [Software](#software)
7. [Mediciones y resultados](#mediciones-y-resultados)
8. [Estructura del repositorio](#estructura-del-repositorio)
9. [Limitaciones y trabajo pendiente](#limitaciones-y-trabajo-pendiente)
10. [Referencias](#referencias)

## Descripción

El operador de un carro RC no ve el estado interno del vehículo mientras este se mueve: se entera de un sobrecalentamiento o de un obstáculo cuando ya es tarde. Este proyecto mide en el carro la **distancia frontal, la inclinación (roll, pitch y yaw), la temperatura de la batería, el motor y la placa, la velocidad y la presencia de obstáculos**, y envía los datos por radio a una **estación base** que los muestra en una página web.

* **Transmisor (en el carro):** una Raspberry Pi Pico 2W lee los sensores, arma el paquete y lo envía con un módulo nRF24L01+.
* **Receptor (estación base):** otra Raspberry Pi Pico 2W recibe el paquete con otro nRF24L01+, lo valida y lo entrega en formato JSON por HTTP usando su Wi-Fi.
* **Interfaz web:** la página consulta la ruta `/datos` del receptor cada 250 ms (4 Hz).

El trabajo incluye el diseño con **Design Thinking**, diagramas de bloques y esquemáticos, y la **caracterización del enlace** con un analizador de espectros (Anritsu MS2724B) y un analizador lógico (Logic 2).

## Objetivos

**General:** diseñar, construir y caracterizar un sistema de telemetría inalámbrica que transmita en tiempo real variables de un carro RC escala 1:10 hacia una estación base, usando placas Raspberry Pi Pico 2W y módulos nRF24L01+ en la banda de 2.4 GHz.

**Específicos:**

* Definir los usuarios y las necesidades del sistema con el enfoque de Design Thinking.
* Integrar en el carro sensores de distancia, inclinación, temperatura, velocidad y detección de obstáculos.
* Implementar el enlace nRF24L01+ entre el transmisor y el receptor, y una interfaz web para visualizar los datos.
* Medir el espectro, el espectrograma y el comportamiento en el tiempo de la señal de 2.4 GHz.
* Registrar con un analizador lógico las señales digitales del bus SPI del receptor.
* Estimar el alcance del enlace y documentar el manual de operación.

## Arquitectura

```text
 1. Adquisición            2. Procesamiento           3. Enlace RF         4. Recepción y          5. Visualización
    (en el carro)             y transmisión                                  servicio

 HC-SR04  (GPIO)  ─┐
 MPU6050  (I2C)   ─┤
 3x DS18B20 (1-Wire)─┼─►  Pico 2W ──SPI──► nRF24L01+ TX ~~~~ 2.4 GHz ~~~~ nRF24L01+ RX ──SPI── Pico 2W ──Wi-Fi/HTTP──► Navegador web
 Sensor Hall (GPIO)─┤        (RP2350)                       GFSK, canal 76                   (servidor /datos)        (panel de telemetría)
 Sensor IR  (GPIO) ─┘
```

| Etapa | Elementos |
|---|---|
| 1. Adquisición | HC-SR04, MPU6050, 3× módulo DS18B20, sensor Hall, sensor infrarrojo |
| 2. Procesamiento y transmisión | Raspberry Pi Pico 2W + nRF24L01+ (TX) |
| 3. Enlace RF | 2.4 GHz, modulación GFSK, canal medido en 2476 MHz (RF_CH = 76) |
| 4. Recepción y servicio | nRF24L01+ (RX) + Raspberry Pi Pico 2W con servidor HTTP |
| 5. Visualización | Navegador web con el panel de telemetría |

## Hardware y materiales

| Material | Cantidad | Función |
|---|---|---|
| Raspberry Pi Pico 2W | 2 | Transmisor y receptor (RP2350, Wi-Fi CYW43439) |
| nRF24L01+ | 2 | Transceptor de 2.4 GHz |
| HC-SR04 | 1 | Distancia frontal por ultrasonido |
| MPU6050 | 1 | Acelerómetro y giroscopio (roll, pitch y yaw) |
| Módulo DS18B20 (sensor de temperatura digital) | 3 | Temperatura de batería (T1), motor (T2) y placa (T3) |
| Sensor Hall | 1 | Velocidad (RPM) |
| Sensor infrarrojo de obstáculos | 1 | Detección de obstáculos |
| Placa perforada, protoboard, caja plástica y cables | varios | Montaje del módulo en el carro |
| Analizador de espectros Anritsu MS2724B | 1 | Medición del enlace de radio |
| Analizador lógico + Logic 2 | 1 | Captura del bus SPI del receptor |

### Conexiones del transmisor

| Dispositivo | Señal | Pin de la Pico 2W | Interfaz |
|---|---|---|---|
| HC-SR04 | Trig / Echo | GP3 / GP4 | GPIO |
| MPU6050 | SDA / SCL | GP0 / GP1 | I2C0 |
| 3× módulo DS18B20 | Datos | GP22 | 1-Wire |
| nRF24L01+ | CE | GP15 | GPIO |
| nRF24L01+ | CSN | GP17 | SPI0 |
| nRF24L01+ | SCK | GP18 | SPI0 |
| nRF24L01+ | MOSI | GP19 | SPI0 TX |
| nRF24L01+ | MISO | GP16 | SPI0 RX |
| Sensor Hall | Señal | por completar | GPIO |
| Sensor infrarrojo | Señal | por completar | GPIO |

* El nRF24L01+ se alimenta siempre a **3.3 V** y su pin IRQ no está conectado.
* El receptor usa los mismos pines del nRF24L01+ (GP15 a GP19).
* El HC-SR04 se alimenta según el módulo (3.3 V o 5 V); con 5 V, el pin Echo debe adaptarse a 3.3 V.

### Conexiones del analizador lógico (receptor)

| Canal de Logic 2 | Señal | Pin de la Pico |
|---|---|---|
| Channel 1 | SCK | GP18 |
| Channel 2 | MOSI | GP19 |
| Channel 3 | MISO | GP16 |
| Channel 4 | CSN | GP17 |
| Channel 5 | CE | GP15 |
| GND | Tierra común | GND |

El canal 0 no estaba conectado y se usó como disparo (flanco de subida). Muestreo a 24 MS/s.

## Protocolos utilizados

| Protocolo | Dónde se usa | Dato clave |
|---|---|---|
| GPIO | HC-SR04, sensor Hall, sensor infrarrojo y CE | El HC-SR04 se mide por el ancho del pulso en Echo: d = v·t/2 con v ≈ 343 m/s |
| I2C | MPU6050 | Bus de 2 hilos (SDA y SCL), dirección 0x68 por defecto |
| 1-Wire | 3 módulos DS18B20 | Un hilo de datos con pull-up; cada sensor tiene un código único de 64 bits |
| SPI | Pico ↔ nRF24L01+ | Modo 0, MSB primero; cada comando empieza con CSN en bajo |
| RF 2.4 GHz (GFSK) | Enlace del carro a la estación base | Frecuencia = 2400 + RF_CH MHz, canales de 1 MHz |
| HTTP y JSON | Receptor ↔ navegador | La página pide `/datos` cada 250 ms |

Comandos SPI del nRF24L01+ observados en las capturas: `0x07` (lee STATUS), `0x17` (lee FIFO_STATUS), `0x61` (lee el paquete recibido, R_RX_PAYLOAD) y `0xFF` (NOP, solo genera reloj mientras el módulo responde).

## Software

* **Transmisor:** inicializa I2C, 1-Wire, GPIO y SPI0, configura el nRF24L01+ en modo TX, lee los sensores, arma el paquete y lo envía en cada periodo de muestreo.
* **Receptor:** configura el nRF24L01+ en modo RX, consulta STATUS y FIFO_STATUS por sondeo y, cuando hay datos, lee el paquete con `0x61`. Actualiza los contadores de paquetes, errores y edad del dato, y atiende las peticiones HTTP a `/datos`.
* **Interfaz web:** muestra distancia, roll, pitch, yaw, RPM y velocidad, y cambia entre EN LÍNEA y SIN CONEXIÓN según responda el receptor.

## Mediciones y resultados

Mediciones del 26 de noviembre de 2026 con el analizador de espectros Anritsu MS2724B y del 27 y 28 de noviembre con Logic 2.

| Aspecto | Resultado |
|---|---|
| Frecuencia central medida | 2476 MHz (canal 76) |
| Ancho de banda (espectrograma, RBW de 100 kHz) | 0.23 MHz a −3 dB, 0.47 MHz a −10 dB y 1.09 MHz a −20 dB |
| Pico del espectrograma | −76 dBm promedio y −60 dBm máximo retenido, cerca de 2475.87 MHz |
| Ráfagas (zero span de 110 ms) | Cerca de 18, de 0.2 a 0.6 ms; 5.6 % de las muestras sobre −53 dBm |
| Ráfaga en 1 ms | Unos 0.35 ms de duración, máximo de −53.0 dBm |
| SPI del receptor | Comando `0x61` (R_RX_PAYLOAD), `STATUS = 0x40` (dato recibido) y CE en alto |
| SCK en la captura de 42 µs | 3.44 MHz; trama de 40.5 µs |
| Registro del receptor | De 104 a 184 paquetes, 0 errores detectados |
| Alcance teórico en espacio libre | 136 m (43 m con 10 dB de margen), con supuestos por confirmar |

**Cómo se lee cada medición:**

* **Espectro con max hold:** conserva el máximo visto en cada frecuencia; por eso aparecen también picos de otros equipos de 2.4 GHz.
* **Espectrograma:** apila 156 barridos entre 2475 y 2477 MHz para ver frecuencia contra tiempo; la energía se concentra entre 2475.5 y 2476.3 MHz.
* **Zero span:** deja el analizador fijo en 2476 MHz y muestra la potencia en el tiempo; permite ver las ráfagas de cada paquete.
* **Analizador lógico:** muestra la secuencia `0x07` → `0x17` → `0x61`: el receptor consulta el módulo y, cuando STATUS indica dato recibido (`0x40`), lee el paquete. Con STATUS = `0x0E` (FIFO vacía) no hay lectura.

**Alcance teórico:** se calculó con la ecuación de Friis, FSPL = 20·log10(d) + 20·log10(f) − 27.55 (d en metros y f en MHz), con potencia de transmisión de −6 dBm, antenas de 2 dBi, sensibilidad de −85 dBm y 2476 MHz. Es un cálculo, no una prueba de campo.

## Estructura del repositorio

```text
.
├── README.md
├── Analizador de espectros/       # CSV originales, gráficas y capturas del Anritsu MS2724B
├── Capturas Analizador Lógico/    # capturas de Logic 2 del bus SPI del receptor
├── Codigos/                       # código del proyecto
├── Diagramas Kicad/               # esquemáticos y diagramas del sistema
├── Fotos/                         # fotos del montaje y del carro RC
├── Captura_Rc.sal                 # captura de Logic 2
├── archivos csv.zip               # CSV de las mediciones
└── Roles.xlsx                     # roles del equipo
```

## Limitaciones y trabajo pendiente

* **Canal y velocidad del enlace:** las mediciones se centraron en 2476 MHz; hay que confirmar el canal y la velocidad (250 kbps, 1 Mbps o 2 Mbps) configurados en el código.
* **Reloj y tamaño de lectura del SPI:** el SCK mide 3.44 MHz en la captura de microsegundos y entre 1.4 y 3.1 kHz en las de milisegundos; la lectura `0x61` tiene 18 bytes en una captura y 4 en otra. Debe aclararse con el código si cambia la velocidad del bus o el ancho del payload.
* **Temperaturas en 0.0 °C** en todo el registro del receptor: revisar la conexión de los módulos DS18B20 al bus (GP22) y su alimentación.
* **Edad del dato** de 18 a 2974 ms (mediana de 482 ms), por encima del periodo de consulta de 250 ms.
* **GPIO del sensor Hall y del infrarrojo** por completar.
* **Prueba de alcance en campo** y medición de la tasa real de pérdida de paquetes: no realizadas.
* **Sesiones del 27 de noviembre:** no mostraron tramas SPI válidas del nRF24L01+ y se repitieron el 28 de noviembre.

## Referencias

1. Raspberry Pi Ltd., *Raspberry Pi Pico 2 W Datasheet* y *RP2350 Datasheet*, 2024.
2. Nordic Semiconductor, *nRF24L01+ Single Chip 2.4GHz Transceiver Product Specification v1.0*, 2008.
3. NXP Semiconductors, *UM10204: I2C-bus specification and user manual*, Rev. 7.0, 2021.
4. InvenSense, *MPU-6000 and MPU-6050 Product Specification*, Rev. 3.4, 2013.
5. Maxim Integrated, *DS18B20 Programmable Resolution 1-Wire Digital Thermometer*.
6. H. T. Friis, «A note on a simple transmission formula», *Proc. IRE*, vol. 34, n.º 5, 1946.
7. T. Brown, *Change by Design*, HarperBusiness, 2009.

## Licencia

Por definir.
