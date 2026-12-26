# Cómo encontrar el valor de tu cámara

[English](FIND-YOUR-VALUE.md) · **Español**

Tu cámara guarda un número, su **valor**, que decide qué canales Wi-Fi puede usar. Puedes averiguar cuál necesitas sin conocimientos especiales. Los pasos 1 a 4 no cambian nada en la cámara.

Los pasos 3 y 4 ya los hemos hecho por ti con todos los modelos que conocemos: el resultado son los [valores que sospechamos](../README.es.md#valores-que-sospechamos). Lo que falta es alguien que los confirme en una cámara real, y con esta guía puedes comprobarlos tú mismo.

Así se arregló la primera cámara: una Nikon ZR comprada en Asia y usada en Europa. Es el ejemplo de cada paso.

## 1. Lee el valor que tiene ahora

Conecta la cámara, abre la herramienta y pulsa **Comprobar cámara**. Muestra el índice Wi-Fi, que es el valor, y sus canales. Apunta el valor.

> **Ejemplo:** la ZR tenía el 16, con los canales de 5 GHz 149-161.

## 2. Comprueba que el problema es la región

Mira en los ajustes de tu router qué canal de 5 GHz usa.

- **No está entre los de la cámara:** el problema es la región. Sigue.
- **Sí está:** el problema es otro. No cambies el valor.

> **Ejemplo:** el router solo llegaba al canal 128 y la cámara empezaba en el 149. Nunca podían verse.

## 3. Averigua qué canales permite Nikon en tu país

Abre el [manual en línea de Nikon](https://onlinemanual.nikonimglib.com/) de **tu modelo exacto** y busca "Compliance information", "Bluetooth and Wi-Fi" o "Specifications", en las notas técnicas. La versión en inglés indica las frecuencias por región. Hay un enlace directo para cada modelo en las [notas técnicas](TECHNICAL.md#regions-of-each-model) de este proyecto (en inglés).

El manual da las frecuencias en MHz. Para convertirlas en canales de 5 GHz, **resta 5000 y divide entre 5**:

| MHz | Canal | | MHz | Canal |
|---|---|---|---|---|
| 5180 | 36 | | 5700 | 140 |
| 5320 | 64 | | 5745 | 149 |
| 5500 | 100 | | 5825 | 165 |

En 2,4 GHz, el manual dice "channel 11" (1-11) o "channel 13" (1-13).

**Si no indica 5 GHz para tu país, para aquí.** Nikon no lo ofrece ahí en ese modelo, y puede que no funcione o que no esté permitido.

> **Ejemplo:** para Europa, el [manual de la ZR](https://onlinemanual.nikonimglib.com/zr/en/15-15.html) da el canal 13, 5180-5700 MHz y 5745-5825 MHz. Es decir, 1-13, y 36-64, 100-140 y 149-165.

## 4. Busca el valor con esos mismos canales

Compáralos con la [tabla de valores](TECHNICAL.md#wi-fi-index-table) (en inglés). **Tienen que coincidir los canales de 2,4 y los de 5 GHz.** Lo normal es que coincidan varios valores, que se diferencian en el ancho máximo: 20, 40 u 80 MHz. El único valor de fábrica visto hasta ahora era el de 80 MHz, así que es el más probable.

Después, compara tu resultado con otras dos pistas:

- La tabla de [valores que sospechamos](../README.es.md#valores-que-sospechamos).
- Los [informes](../../../issues) de cámaras de tu modelo, compradas donde usas la tuya y con el 5 GHz funcionando. Es la mejor prueba.

Si no coinciden, no cambies nada todavía: pregunta en un issue.

> **Ejemplo:** el 5 y el 6 tienen exactamente esos canales. El 6 es el que llega a 80 MHz.

## 5. Pruébalo

1. Lee los [riesgos](../README.es.md#elegir-el-valor-a-mano). A partir de aquí sí cambias la cámara.
2. Carga la batería y conecta la cámara.
3. Pulsa **Elegir el valor a mano**, acepta los avisos y elige el valor. La herramienta guarda el que tenías.
4. Apaga la cámara, enciéndela y pulsa **Comprobar otra vez**. El valor nuevo debería seguir ahí.
5. Busca tu red de 5 GHz, conéctate y transfiere un archivo.

**Prueba un valor, no uno detrás de otro.** Si la cámara lo rechaza o la herramienta avisa de un fallo, no lo repitas.

Si no funciona, vuelve al valor original con la herramienta, o elige el que apuntaste.

> **Ejemplo:** la ZR aceptó el 6, lo conservó al reiniciar, encontró la red de 5 GHz y transfirió archivos.

## 6. Cuéntanos cómo ha ido

Pulsa **Copiar informe** y [publícalo](../../../issues/new?template=camera-report.md), aunque no haya funcionado. Con tu resultado, la próxima persona con tu modelo ya no tendrá que adivinar.

## Para quien quiera ir más allá

La lista de valores sale de leer el firmware de una Z5 (1.50) y una Z8 (3.12): el código que convierte cada valor en canales y ancho. Se supone que los demás modelos usan la misma lista. Si sabes analizar el firmware de otro modelo, las [notas técnicas](TECHNICAL.md) (en inglés) dicen qué buscar, y nos encantaría saber si coincide. Comparte solo lo que descubras, nunca el firmware de Nikon.
