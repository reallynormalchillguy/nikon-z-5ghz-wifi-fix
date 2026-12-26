# nikon-z-5ghz-wifi-fix

[English](README.md) · **Español**

¿Tu Nikon Z de importación ve las redes de 2,4 GHz pero nunca la tuya de 5 GHz? Esta herramienta muestra qué canales Wi-Fi puede usar la cámara y permite cambiar su región Wi-Fi a la del lugar donde la usas. Por USB y sin tocar el firmware.

> **Beta, sin ninguna garantía.** Hasta ahora ha cambiado la región de una cámara: una Nikon ZR con firmware V2.00, de Asia a Europa. Ahora encuentra redes de 5 GHz y transfiere archivos por ellas, y volver a la región original también funciona. En las cámaras sin probar no ofrece regiones, pero puedes elegir el valor a mano si lo has investigado. Mira [la tabla](#cámaras).

![La herramienta compara los canales actuales de la cámara con los de la región elegida](docs/window-es.png)

## El problema

Las Nikon Z guardan una **región Wi-Fi** que decide qué canales puede usar la cámara. Por ejemplo:

| | Canales de 5 GHz |
|---|---|
| ZR vendida en Asia | 149-161 |
| Routers domésticos en Europa | 36-64 y 100-140 |

No hay ningún canal en común, así que la cámara nunca muestra la red. No está rota, y cambiar la contraseña del Wi-Fi no sirve.

Puede pasar con cualquier cámara comprada en una parte del mundo y usada en otra. Esta herramienta cambia solo la región Wi-Fi. **No** toca el firmware, la región de venta ni los idiomas del menú.

## Regiones

Son las que [Nikon indica para la ZR](https://onlinemanual.nikonimglib.com/zr/en/15-15.html):

| Región | 2,4 GHz | 5 GHz |
|---|---|---|
| Europa, Reino Unido, Turquía, Israel, India | 1-13 | 36-64, 100-140, 149-165 |
| Asia, Oriente Medio, casi toda África, Armenia | 1-11 | 149-161 |
| EE. UU., Canadá, México, Australia, Nueva Zelanda, Fiyi | 1-11 | 36-64, 100-116, 132-140, 149-165 |
| Resto de América | 1-11 | 36-64, 149-161 |
| Georgia, Azerbaiyán, Argelia, Egipto, Marruecos, República del Congo | 1-11 | 36-64 |

Son los canales que puede usar la **cámara**. Tu router puede ofrecer menos: en Europa, la mayoría de routers domésticos no tienen los 149-165.

**En otros modelos son distintas**: mira [docs/TECHNICAL.md](docs/TECHNICAL.md#regions-of-each-model) (en inglés). ¿No está tu país, o estás en Japón? El manual de Nikon en inglés no lo indica, así que la herramienta no lo ofrece.

## Cámaras

| Cámara | Firmware | 5 GHz según Nikon | Lectura | Cambiar región |
|---|---|---|---|---|
| **ZR** | V2.00 | [Según la región](https://onlinemanual.nikonimglib.com/zr/en/15-15.html) | ✅ Probada | ✅ **Probado de Asia a Europa, y la vuelta atrás** (1 cámara). Otras regiones: ⚠️ |
| ZR | otro | Según la región | ⚠️ Sin probar | 🔎 Solo a mano |
| Z5 II | cualquiera | [Según la región](https://onlinemanual.nikonimglib.com/z5II/en/compliance_information_385.html) | ⚠️ Sin probar | 🔎 Solo a mano |
| Z6 III | cualquiera | [Según la región](https://onlinemanual.nikonimglib.com/z6III/en/bluetooth_and_wi-fi_403.html) | ⚠️ Sin probar | 🔎 Solo a mano |
| Z8 | cualquiera | [Según la región](https://onlinemanual.nikonimglib.com/z8/en/bluetooth_and_wi-fi_392.html) | ⚠️ Sin probar | 🔎 Solo a mano ¹ |
| Z50 II | cualquiera | [Según la región](https://onlinemanual.nikonimglib.com/z50II/en/15-15.html) | ⚠️ Sin probar | 🔎 Solo a mano |
| Z f | cualquiera | [Según la región](https://onlinemanual.nikonimglib.com/zf/en/bluetooth_and_wi-fi_guid-06532284-9899-b3f6-ae6f-36f547f70f07_331.html) | ⚠️ Sin probar | 🔎 Solo a mano |
| Z9 | cualquiera | [Según la región](https://onlinemanual.nikonimglib.com/z9/en/bluetooth_and_wi-fi_guid-05d29ed9-d695-0127-d42d-e2c4039eb887_313.html) | ⚠️ Sin probar | 🔎 Solo a mano |
| Z6 II, Z7 II | cualquiera | [Según la región](https://onlinemanual.nikonimglib.com/z7II_z6II/en/15_technical_notes_16.html) | ⚠️ Sin probar | 🔎 Solo a mano |
| Z5 | cualquiera | [Solo en América](https://onlinemanual.nikonimglib.com/z5/en/15_technical_notes_08.html) | ⚠️ Sin probar | 🔎 Solo a mano ¹ ² |
| Z fc | cualquiera | [Solo en América](https://onlinemanual.nikonimglib.com/zfc/en/15-15.html) | ⚠️ Sin probar | 🔎 Solo a mano ² |
| Z6, Z7, Z50 | cualquiera | Regiones sin confirmar | ⚠️ Sin probar | 🔎 Solo a mano |
| Z30 | cualquiera | [No](https://onlinemanual.nikonimglib.com/z30/en/15-15.html) | ⚠️ Sin probar | 🔎 Solo a mano |
| Cualquier otra Nikon Z | cualquiera | Se desconoce | ⚠️ Sin probar | 🔎 Solo a mano |

✅ funcionó en una cámara real · ⚠️ nadie lo ha confirmado · 🔎 la herramienta no ofrece regiones, pero puedes elegir el valor tú mismo

¹ El firmware de la Z8 (3.12) y el de la Z5 (1.50) tienen la misma orden y la misma tabla de regiones. Nunca se ha probado en una real.
² Nikon solo indica 5 GHz para este modelo en América, así que no indica ningún valor de 5 GHz para Europa o Asia.


### Si tu cámara no está probada

La herramienta no le cambia la región. Si has investigado qué valor necesita tu cámara, pulsa **Elegir el valor a mano**. Te pide aceptar tres avisos y después muestra todos los valores cuyos canales se conocen. Funciona con cualquier Nikon Z. Para encontrar el valor correcto:

1. Busca [un informe](../../issues) del mismo modelo, comprado donde usas la tuya y con el 5 GHz funcionando. Su `wifi_index` es la mejor pista.
2. Si no hay ninguno, mira [lo que se sabe de cada modelo](docs/TECHNICAL.md#regions-of-each-model) (en inglés). Esos valores están deducidos de los manuales de Nikon, no probados.
3. Comprueba la cámara, elige el valor y cuéntanos cómo ha ido. Así es como una cámara pasa a estar probada.

Es la forma más arriesgada de usar la herramienta: nadie ha comprobado que ese valor sea el correcto para tu cámara. Los valores del 29 en adelante solo se han visto en la Z8.

## Antes de usarla

- **Bajo tu responsabilidad.** Cambia un ajuste interno mediante el modo de servicio de la cámara. Puede afectar a la garantía, y nadie puede prometer que nada salga mal.
- **Mucho más si eliges el valor a mano.** Puede que la cámara simplemente lo rechace. Pero si ese modelo entiende la orden de otra forma, podría dejar de funcionar bien y necesitar una reparación, y volver atrás usa esa misma orden.
- **Elige el lugar donde estás.** Las normas de radio cambian según el país, y usar canales no permitidos donde estás puede ser ilegal. Si viajas, vuelve a cambiarla.
- **Pon el 5 GHz del router en un canal fijo** que tu cámara vaya a tener en la región que elijas. Del 36 al 48 suelen servir, menos en Asia.

## Cómo se usa

Es un solo archivo, con ventana y botones. Sin comandos. Está en español e inglés, y sigue el modo claro u oscuro de tu sistema.

1. **Instala [Python](https://www.python.org/downloads/)** 3.10 o posterior, si no lo tienes.
2. **Descarga** [`nikon_z_5ghz_wifi_fix.py`](nikon_z_5ghz_wifi_fix.py): ábrelo y pulsa el botón de descarga ("Download raw file").
3. **Conecta una sola cámara** por USB, enciéndela y cierra NX Studio y programas parecidos.
4. **Haz doble clic en el archivo** y pulsa **Comprobar cámara**. Comprobar nunca cambia nada.

La primera vez pide descargar un componente pequeño, [nzlang](https://github.com/loglux/NikonZLanguageUnlock), en una carpeta propia.

Si tu cámara está probada, **elige dónde la usas**. La ventana muestra qué canales ganas y cuáles pierdes. Carga la batería y pulsa **Cambiar región**. Después, apaga la cámara, enciéndela y busca tu red de 5 GHz.

**Para deshacerlo**, comprueba la cámara otra vez y pulsa **Volver a la región original**. Solo funciona en el ordenador con el que se hizo el cambio, porque ahí se guarda el valor que tenía la primera vez, en la carpeta `.nikon-z-5ghz-wifi-fix` de tu usuario.

**Si la herramienta avisa de un fallo durante el cambio, no lo repitas.** Abre un issue con el texto completo.

En Windows usa el controlador normal de la cámara, sin Zadig. En Linux y macOS usa libusb. **Probada en Windows con una ZR real. En Linux y macOS solo se ha probado con cámaras simuladas.**

## Ayuda a añadir tu cámara

El informe más útil es el de alguien que **usa la cámara donde la compró y tiene el 5 GHz funcionando**: muestra el valor que Nikon pone de fábrica para esa región. Comprueba tu cámara, pulsa **Copiar informe** y [abre un informe de cámara](../../issues/new?template=camera-report.md). No lleva número de serie. Más detalles en [CONTRIBUTING.md](CONTRIBUTING.md) (en inglés).

## Cómo funciona

En [docs/TECHNICAL.md](docs/TECHNICAL.md) (en inglés) están la tabla de regiones, las órdenes de servicio, y qué está demostrado y qué no.

## Créditos y licencia

MIT. La conexión USB es [nzlang](https://github.com/loglux/NikonZLanguageUnlock), de Vladislav Sorokin; más en [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Desarrollado con ayuda de Claude (Anthropic).

Sin relación con Nikon. "Nikon" es una marca de Nikon Corporation. Este repositorio no contiene firmware de Nikon; por favor, no lo publiques aquí.
