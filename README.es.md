# nikon-z-5ghz-wifi-fix

[English](README.md) · **Español**

¿Tu Nikon Z de importación ve las redes de 2,4 GHz pero nunca la tuya de 5 GHz? Puede ser por esto, y esta herramienta lo comprueba por USB.

> **Beta. El arreglo se ha probado en una sola cámara: una Nikon ZR con firmware V2.00.** En los demás modelos, la herramienta solo lee.

## El problema

Las Nikon Z guardan una **región Wi-Fi** que decide qué canales puede usar la cámara.

| | Canales de 5 GHz |
|---|---|
| ZR vendida en Asia | 149-161 |
| Muchos routers domésticos europeos | 36-64 y 100-128 |

No hay ningún canal en común, así que la cámara nunca muestra la red. No está rota, y cambiar la contraseña del Wi-Fi no sirve.

En la ZR, esta herramienta cambia la región Wi-Fi de la regla asiática a la que Nikon indica para Europa. **No** toca el firmware, la región de venta ni los idiomas del menú.

## Cámaras

| Cámara | Firmware | Nikon indica 5 GHz en Europa | Lectura | Arreglo |
|---|---|---|---|---|
| **ZR** | V2.00 | [Sí](https://onlinemanual.nikonimglib.com/zr/en/15-15.html) | ✅ Probada | ✅ **Probado** (1 cámara) |
| ZR | otro | Sí | ⚠️ Sin probar | 🔒 Desactivado |
| Z5 | V1.50 | [No, solo 2,4 GHz](https://onlinemanual.nikonimglib.com/z5/en/15_technical_notes_08.html) | ⚠️ Sin probar | 🔒 Desactivado ¹ |
| Z8 | cualquiera | [Sí](https://onlinemanual.nikonimglib.com/z8/en/bluetooth_and_wi-fi_392.html) | ⚠️ Sin probar | 🔒 Desactivado ² |
| Z5 II | cualquiera | [Sí](https://onlinemanual.nikonimglib.com/z5II/en/compliance_information_385.html) | ⚠️ Sin probar | 🔒 Desactivado |
| Z6 III | cualquiera | [Sí](https://onlinemanual.nikonimglib.com/z6III/en/bluetooth_and_wi-fi_403.html) | ⚠️ Sin probar | 🔒 Desactivado |
| Z50 II | cualquiera | [Sí](https://onlinemanual.nikonimglib.com/z50II/en/15-15.html) | ⚠️ Sin probar | 🔒 Desactivado |
| Z f | cualquiera | [Sí](https://onlinemanual.nikonimglib.com/zf/en/bluetooth_and_wi-fi_guid-06532284-9899-b3f6-ae6f-36f547f70f07_331.html) | ⚠️ Sin probar | 🔒 Desactivado |
| Z9 | cualquiera | [Sí](https://onlinemanual.nikonimglib.com/z9/en/bluetooth_and_wi-fi_guid-05d29ed9-d695-0127-d42d-e2c4039eb887_313.html) | ⚠️ Sin probar | 🔒 Desactivado |
| Z fc | cualquiera | [No, solo en América](https://onlinemanual.nikonimglib.com/zfc/en/15-15.html) | ⚠️ Sin probar | 🔒 Desactivado |
| Z30 | cualquiera | [No, solo 2,4 GHz](https://onlinemanual.nikonimglib.com/z30/en/15-15.html) | ⚠️ Sin probar | 🔒 Desactivado |
| Z6, Z7, Z6 II, Z7 II, Z50 | cualquiera | Sin comprobar | ⚠️ Sin probar | 🔒 Desactivado |

✅ funcionó en una cámara real · ⚠️ debería funcionar, nadie lo ha confirmado · 🔒 la herramienta se niega a escribir

¹ El ajuste existe en el firmware de la Z5, pero Nikon no indica 5 GHz para la Z5 en Europa.
² El firmware de la Z8 (3.12) tiene la misma orden y la misma tabla de regiones. Nunca se ha probado en una Z8 real.

## Antes de usarla

- **Bajo tu responsabilidad.** El arreglo cambia un ajuste interno mediante el modo de servicio de la cámara. Puede afectar a la garantía, y nadie puede prometer que nada salga mal.
- **Solo para usar en Europa.** La lista europea de Nikon para la ZR excluye Armenia, Azerbaiyán y Georgia. En otras regiones, esos canales pueden no estar permitidos.
- **Prueba antes tu red.** Pon el 5 GHz del router en un canal fijo entre 36 y 48.

## Instalación

Necesitas [Python 3.10 o posterior](https://www.python.org/downloads/).

```
pip install https://github.com/reallynormalchillguy/nikon-z-5ghz-wifi-fix/archive/refs/heads/main.zip
```

En Windows usa el controlador normal de la cámara, sin Zadig. En Linux y macOS usa libusb. **Solo se ha probado con una cámara real en Windows.**

## Uso

Conecta **una sola** cámara por USB, enciéndela y cierra NX Studio y programas parecidos.

**1. Comprobar. Nunca escribe nada.**
```
nikon-z-5ghz-wifi-fix
```

**2. Arreglar, solo si el paso 1 te lo indica.** Carga antes la batería. Tendrás que escribir `CAMBIAR` para confirmar.
```
nikon-z-5ghz-wifi-fix fix
```

**3. Apaga la cámara, enciéndela**, repite el paso 1 y busca tu red de 5 GHz.

**Para deshacerlo:**
```
nikon-z-5ghz-wifi-fix restore
```
El valor original se guarda en la carpeta `.nikon-z-5ghz-wifi-fix` de tu usuario. Solo se puede deshacer en el ordenador con el que se hizo el cambio.

Si no encuentra el comando, usa `python -m nikon_z_5ghz_wifi_fix`. Añade `--lang es` o `--lang en` para elegir idioma.

**Si sale un error durante el arreglo, no lo repitas.** Abre un issue con el texto completo.

## Ayuda a añadir tu cámara

El informe más útil es el de alguien que **compró la cámara en Europa y tiene el 5 GHz funcionando**: muestra el valor que Nikon pone de fábrica. Ejecuta el paso 1 y [abre un informe de cámara](../../issues/new?template=camera-report.md). No lleva número de serie. Más detalles en [CONTRIBUTING.md](CONTRIBUTING.md) (en inglés).

## Cómo funciona

En [docs/TECHNICAL.md](docs/TECHNICAL.md) (en inglés) están la tabla de regiones, las órdenes de servicio, y qué está demostrado y qué no.

## Créditos y licencia

MIT. La conexión USB es [nzlang](https://github.com/loglux/NikonZLanguageUnlock), de Vladislav Sorokin; más en [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Desarrollado con ayuda de Claude (Anthropic).

Sin relación con Nikon. "Nikon" es una marca de Nikon Corporation. Este repositorio no contiene firmware de Nikon; por favor, no lo publiques aquí.
