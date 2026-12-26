# Comprueba el valor antes de cambiarlo

[English](CHECK-YOUR-VALUE.md) · **Español**

Tu cámara guarda un número, su **valor**, que decide qué canales Wi-Fi puede usar. La [tabla de valores que sospechamos](../README.es.md#valores-que-sospechamos) dice cuál creemos que necesita cada modelo. Con esta guía puedes asegurarte antes de tocar la cámara. **Los pasos 1 a 3 no cambian nada.**

El ejemplo es la primera cámara que se arregló: una Nikon ZR comprada en Asia y usada en Europa.

## 1. Lee el valor que tiene ahora

Conecta la cámara, abre la herramienta y pulsa **Comprobar cámara**. Muestra el índice Wi-Fi, que es el valor, y sus canales. **Apunta el valor.**

> **Ejemplo:** la ZR tenía el 16, con los canales de 5 GHz 149-161.

## 2. Comprueba que el problema es la región

Mira en los ajustes de tu router qué canal de 5 GHz usa.

- **No está entre los de la cámara:** el problema es la región. Sigue.
- **Sí está:** el problema es otro. No cambies el valor.

> **Ejemplo:** el router solo llegaba al canal 128 y la cámara empezaba en el 149. Nunca podían verse.

## 3. Busca tu modelo en la tabla

Busca tu modelo y tu región en la [tabla de valores que sospechamos](../README.es.md#valores-que-sospechamos).

- **Da un número:** comprueba que los canales de ese valor en la [lista](TECHNICAL.md#wi-fi-index-table) (en inglés) incluyen el de tu router.
- **Dice "desactivado":** la cámara tiene 5 GHz, pero Nikon no lo ofrece en tu región. Puede que otro valor lo active, pero de momento solo se ha hecho en una Z5, y puede que no esté permitido. Pregunta en un issue antes de probar.
- **Dice "no consta":** Nikon no menciona 5 GHz para ese modelo en ningún sitio. No cambies el valor.
- **Tu país o tu modelo no está:** [mira más abajo](#si-tu-país-o-tu-modelo-no-está-en-la-tabla).

Mira también los [informes](../../../issues). Uno de tu mismo modelo, comprado donde usas la tuya y con el 5 GHz funcionando, es la mejor prueba. Si no coincide con la tabla, no cambies nada todavía y pregunta en un issue.

> **Ejemplo:** para una ZR en Europa, la tabla dice 6. Sus canales incluyen los 36-64 y 100-140, que son los que usa el router.

## 4. Pruébalo

1. Lee los [riesgos](../README.es.md#los-riesgos). A partir de aquí sí cambias la cámara.
2. Carga la batería y conecta la cámara.
3. Pulsa **Elegir el valor a mano**, acepta los avisos y elige el valor. La herramienta guarda el que tenías.
4. Apaga la cámara, enciéndela y pulsa **Comprobar otra vez**. El valor nuevo debería seguir ahí.
5. Busca tu red de 5 GHz, conéctate y transfiere un archivo.

**Prueba un valor, no uno detrás de otro.** Si la cámara lo rechaza o la herramienta avisa de un fallo, no lo repitas.

Si no funciona, vuelve al valor original con la herramienta, o elige el que apuntaste.

> **Ejemplo:** la ZR aceptó el 6, lo conservó al reiniciar, encontró la red de 5 GHz y transfirió archivos.

## 5. Cuéntanos cómo ha ido

Pulsa **Copiar informe** y [publícalo](../../../issues/new?template=camera-report.md), aunque no haya funcionado. Así es como un "?" de la tabla se convierte en un ✅.

## Si tu país o tu modelo no está en la tabla

Mira primero los [valores de cada modelo](TECHNICAL.md#regions-of-each-model) (en inglés). Incluyen países que no siguen la tabla, como Ucrania, Georgia, India o Australia.

Si tampoco está ahí, puedes averiguarlo como hicimos con los demás:

1. Abre el [manual en línea de Nikon](https://onlinemanual.nikonimglib.com/) de **tu modelo exacto**, en inglés. En las notas técnicas, busca "Compliance information", "Bluetooth and Wi-Fi" o "Specifications".
2. Busca las frecuencias Wi-Fi de tu país. Para convertir los MHz en canales de 5 GHz, **resta 5000 y divide entre 5**. Por ejemplo, 5180 es el canal 36, y 5320 es el 64. En 2,4 GHz, "channel 11" significa 1-11, y "channel 13" significa 1-13.
3. Busca en la [lista de valores](TECHNICAL.md#wi-fi-index-table) los que tienen exactamente esos canales, tanto en 2,4 como en 5 GHz. Si hay varios, se diferencian en el ancho máximo. El que llega a más MHz es el más probable: así era el único valor de fábrica visto hasta ahora.
4. Antes de probarlo, compártelo en un [issue](../../../issues).

La lista sale de leer el firmware de una Z5 (1.50) y una Z8 (3.12), y se supone que los demás modelos usan la misma. Si puedes comprobarlo en otro modelo, cuéntanos lo que descubras, pero no compartas el firmware de Nikon.
