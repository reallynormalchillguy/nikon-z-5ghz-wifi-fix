# nikon-z-5ghz-wifi-fix

[English](README.md) · **Español**

¿Tu Nikon Z de importación ve las redes de 2,4 GHz pero nunca la tuya de 5 GHz? Esta herramienta te enseña qué canales Wi-Fi puede usar la cámara y cambia su región Wi-Fi a la del lugar donde la usas. Por USB y sin tocar el firmware.

Cada cámara guarda un número que decide qué canales Wi-Fi puede usar. Si tu modelo aún no está probado, o quieres más control, también puedes [**elegir ese número tú mismo**](#elegir-el-valor-a-mano).

> **Beta, sin ninguna garantía.** Solo se ha probado en dos cámaras: una Nikon ZR y una Nikon Z5.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/window-es-dark.png">
  <img alt="La herramienta compara los canales actuales de la cámara con los de la región elegida" src="docs/window-es.png" width="440">
</picture>

## Por qué pasa

Las Nikon Z guardan una **región Wi-Fi** que decide qué canales pueden usar. Por ejemplo:

| | Canales de 5 GHz |
|---|---|
| ZR vendida en Asia | 149-161 |
| Routers domésticos en Europa | 36-64 y 100-140 |

No coincide ninguno, así que la cámara nunca muestra la red. No está rota, y cambiar la contraseña del Wi-Fi no sirve.

## ¿Funciona con mi cámara?

- ✅ **ZR con firmware V2.00: probada**, de Asia a Europa y vuelta atrás. Las demás regiones están sin probar.
- ✅ **Z5 con firmware 1.50: probada** en Europa, donde Nikon trae sus 5 GHz desactivados. Con el valor 10 encuentra redes de 5 GHz. Volver atrás y las demás regiones están sin probar.
- ⚠️ **Cualquier otra Nikon Z, u otro firmware: sin probar.** La herramienta no ofrece regiones, pero puedes [**elegir el valor a mano**](#elegir-el-valor-a-mano).

### Valores que sospechamos

El valor es el número que guarda la cámara para elegir sus canales. La herramienta lo muestra como "Índice Wi-Fi". **Solo los marcados con ✅ se han visto en una cámara real.** Los demás son lo que sospechamos tras comparar los canales de los manuales de Nikon con la lista de valores.

| Cámara | Europa | Asia | EE. UU., Canadá, México | Resto de América |
| --- | --- | --- | --- | --- |
| **ZR** | **6 ✅** | 16 ✅ | 22 ? | 24 ? |
| Z5 II, Z6 III | 6 ? | 16 ? | 22 ? | 24 ? |
| Z8 | 6 ? | 16 ? | 31 ? | 39 ? |
| Z50 II | 10 ? | 16 ? | 22 ? | 24 ? |
| Z f, Z9, Z6, Z6 II, Z7, Z7 II, Z50 | 10 ? | desactivado | 22 ? | 24 ? |
| **Z5** | **10 ✅** \* | desactivado | 22 ? | 24 ? |
| Z fc | desactivado | desactivado | 22 ? | 24 ? |
| Z30 | no consta | no consta | no consta | no consta |

✅ visto en una cámara real · ? sospecha sin confirmar · "desactivado": la cámara tiene 5 GHz, pero Nikon no lo ofrece en esa región · "no consta": Nikon no menciona 5 GHz para ese modelo en ningún sitio

\* Nikon no ofrece 5 GHz en la Z5 en Europa, así que puede que no esté permitido. Que sepamos, es el primer informe de una Z5 que usa canales de 5 GHz en una región donde Nikon los trae desactivados. Si conoces uno anterior, [cuéntanoslo](../../issues).

**¿Estás en África, Oriente Medio u Oceanía?** Mira los [valores de cada modelo](docs/TECHNICAL.md#regions-of-each-model) (en inglés). Hay otros países que tampoco siguen la tabla, como Ucrania, Georgia o India.

**Si pone "desactivado"**, puede que otro valor active los 5 GHz. De momento solo se ha hecho en una Z5. Como Nikon no los ofrece ahí en ese modelo, puede que no estén permitidos.

**Antes de usar un número de la tabla, [compruébalo con la guía](docs/COMPRUEBA-TU-VALOR.md).** Comprobarlo lleva unos minutos y no cambia nada.

## Antes de usarla

- **Es bajo tu responsabilidad.** Cambia un ajuste interno mediante el modo de servicio de la cámara. Puede afectar a la garantía, y nadie puede prometer que nada salga mal.
- **Elige el lugar donde usas la cámara.** Cada país permite unos canales Wi-Fi distintos, y usar otros puede ser ilegal.

## Cómo se usa

1. **Instala [Python](https://www.python.org/downloads/)** 3.10 o posterior, si no lo tienes.
2. **Descarga** `nikon_z_5ghz_wifi_fix.py` de la [última versión](../../releases/latest), en "Assets".
3. **Carga la batería**, conecta una sola cámara por USB y enciéndela. Cierra NX Studio y programas parecidos.
4. **Haz doble clic en el archivo** y pulsa **Comprobar cámara**. Esto solo lee, no cambia nada.
5. **Elige dónde usas la cámara** y pulsa **Cambiar región**. Si tu cámara no está probada, verás **Elegir el valor a mano** en su lugar: [lee antes esto](#elegir-el-valor-a-mano).
6. **Apaga la cámara, enciéndela** y busca tu red de 5 GHz.

La primera vez pide descargar un componente pequeño, [nzlang](https://github.com/loglux/NikonZLanguageUnlock), en una carpeta propia.

**Para deshacerlo**, comprueba la cámara otra vez y pulsa **Volver a la región original**. Hazlo en el mismo ordenador, porque ahí se guarda el valor que tenía.

**Si avisa de un fallo durante el cambio, no lo repitas.** [Abre un informe](../../issues/new?template=camera-report.md) con el texto completo.

Probada en Windows con una ZR y una Z5 reales. En Linux y macOS solo se ha probado con cámaras simuladas.

## Elegir el valor a mano

Es la opción más potente de la herramienta. En lugar de elegir una región, eliges tú el valor exacto que guarda la cámara.

**No hay un valor que sirva para todas las cámaras.** El correcto depende de tu modelo y de dónde la usas, así que no copies el de un modelo distinto.

- **Puedes probarla en cualquier Nikon Z**, aunque nadie haya probado aún ese modelo.
- **47 valores para elegir**, cada uno con sus canales de 2,4 y 5 GHz y su ancho máximo (20, 40 u 80 MHz).
- **Guarda el valor original** antes de cambiar nada, para poder volver atrás.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/by-hand-es-dark.png">
  <img alt="Lista de valores con sus canales y su ancho máximo" src="docs/by-hand-es.png" width="440">
</picture>

**Cómo se usa:** comprueba la cámara, pulsa **Elegir el valor a mano**, acepta los tres avisos y elige un valor de la lista.

**¿Cuál necesito?** Busca tu modelo en los [valores que sospechamos](#valores-que-sospechamos).

### Compruébalo antes de cambiarlo

**No copies sin más el número de la tabla.** En unos minutos, y sin cambiar nada, puedes comprobar si el problema es de verdad la región y si ese valor encaja con tu router.

**[Sigue la guía paso a paso →](docs/COMPRUEBA-TU-VALOR.md)**

### Los riesgos

> **También es la opción más arriesgada.** Puede que la cámara simplemente rechace el valor. Pero si tu modelo entiende la orden de otra forma, podría dejar de funcionar bien y necesitar una reparación. Volver atrás usa esa misma orden, así que no está garantizado. Los canales de la lista se leyeron en el firmware de la Z5 y la Z8, y en otros modelos podrían ser distintos. Los valores del 29 en adelante solo se han visto en la Z8.

## Ayuda a añadir tu cámara

Comprueba tu cámara, pulsa **Copiar informe** y [publícalo aquí](../../issues/new?template=camera-report.md). No lleva número de serie.

El más útil es el de alguien que **usa la cámara donde la compró y tiene el 5 GHz funcionando**, porque muestra el valor de fábrica de esa región. Si has elegido un valor a mano, cuéntanos también cómo ha ido, aunque no haya funcionado.

## Más información

- [Notas técnicas](docs/TECHNICAL.md): regiones, valores, órdenes, y qué está demostrado y qué no (en inglés).
- [Cómo colaborar](CONTRIBUTING.md) (en inglés).

La herramienta cambia solo la región Wi-Fi. No toca el firmware, la región de venta ni los idiomas del menú.

## Créditos y licencia

Copyright (C) 2026 reallynormalchillguy. [GPL-3.0 o posterior](LICENSE): si repartes una versión modificada, reparte también su código, con la misma licencia. La conexión USB es [nzlang](https://github.com/loglux/NikonZLanguageUnlock), de Vladislav Sorokin; más en [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Desarrollado con ayuda de Claude (Anthropic).

Sin relación con Nikon. "Nikon" es una marca de Nikon Corporation. Este repositorio no contiene firmware de Nikon; por favor, no lo publiques aquí.
