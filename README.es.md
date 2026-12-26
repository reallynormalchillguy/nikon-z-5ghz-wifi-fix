# nikon-z-5ghz-wifi-fix

[English](README.md) · **Español**

¿Tu Nikon Z de importación ve las redes de 2,4 GHz pero nunca la tuya de 5 GHz? Puede ser por esto, y esta herramienta lo comprueba por USB.

> **Beta. El arreglo se ha probado en una sola cámara: una Nikon ZR con firmware V2.00.** En los demás modelos, la herramienta solo lee.

![La herramienta muestra que la cámara y los routers europeos no comparten ningún canal de 5 GHz](docs/window-es.png)

## El problema

Las Nikon Z guardan una **región Wi-Fi** que decide qué canales puede usar la cámara.

| | Canales de 5 GHz |
|---|---|
| ZR vendida en Asia | 149-161 |
| Routers domésticos en Europa | 36-64 y 100-140 |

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

## Cómo se usa

Es un solo archivo, con ventana y botones. Sin comandos.

1. **Instala [Python](https://www.python.org/downloads/)** 3.10 o posterior, si no lo tienes.
2. **Descarga** [`nikon_z_5ghz_wifi_fix.py`](nikon_z_5ghz_wifi_fix.py): ábrelo y pulsa el botón de descarga ("Download raw file").
3. **Conecta una sola cámara** por USB, enciéndela y cierra NX Studio y programas parecidos.
4. **Haz doble clic en el archivo** y pulsa **Comprobar cámara**. Comprobar nunca cambia nada.

La primera vez pide descargar un componente pequeño, [nzlang](https://github.com/loglux/NikonZLanguageUnlock), en una carpeta propia.

Si tu cámara tiene el problema ya probado, aparece el botón **Cambiar a la región europea**. Carga antes la batería. Después, apaga la cámara, enciéndela y busca tu red de 5 GHz.

**Para deshacerlo**, comprueba la cámara otra vez y pulsa **Volver a la región original**. Solo funciona en el ordenador con el que se hizo el cambio, porque el valor original se guarda ahí, en la carpeta `.nikon-z-5ghz-wifi-fix` de tu usuario.

**Si la herramienta avisa de un fallo durante el cambio, no lo repitas.** Abre un issue con el texto completo.

En Windows usa el controlador normal de la cámara, sin Zadig. En Linux y macOS usa libusb. **El método se probó con una cámara real en Windows; esta ventana solo se ha probado con cámaras simuladas.**

## Ayuda a añadir tu cámara

El informe más útil es el de alguien que **compró la cámara en Europa y tiene el 5 GHz funcionando**: muestra el valor que Nikon pone de fábrica. Comprueba tu cámara, pulsa **Copiar informe** y [abre un informe de cámara](../../issues/new?template=camera-report.md). No lleva número de serie. Más detalles en [CONTRIBUTING.md](CONTRIBUTING.md) (en inglés).

## Cómo funciona

En [docs/TECHNICAL.md](docs/TECHNICAL.md) (en inglés) están la tabla de regiones, las órdenes de servicio, y qué está demostrado y qué no.

## Créditos y licencia

MIT. La conexión USB es [nzlang](https://github.com/loglux/NikonZLanguageUnlock), de Vladislav Sorokin; más en [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Desarrollado con ayuda de Claude (Anthropic).

Sin relación con Nikon. "Nikon" es una marca de Nikon Corporation. Este repositorio no contiene firmware de Nikon; por favor, no lo publiques aquí.
