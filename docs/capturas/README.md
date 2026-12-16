# Galería de Dynamis 2.3

[Volver al proyecto](../../README.md) · [Guía de modelos](../MODELOS.md) · [Descargar para Windows](https://github.com/Lumarri/fisica-dinamica/releases/latest)

Selecciona cualquier captura para verla a tamaño completo.

[Inicio y catálogo](#inicio-y-catálogo) · [Partículas](#partículas) · [Dinámica y probabilidad](#dinámica-y-probabilidad) · [Geometría y grafos](#geometría-y-grafos) · [Fórmulas y datos](#fórmulas-y-datos)

## Inicio y catálogo

### Elegir un experimento

En **Inicio** puedes elegir un área de estudio o abrir un ejemplo destacado, como la banda de Möbius o el transporte en una red 3D.

[![Pantalla de inicio con 30 modelos, 68 ejemplos y accesos a las siete áreas de estudio.](inicio.png)](inicio.png)

### Consultar una partícula

El **Catálogo** permite buscar por nombre o familia y comparar la masa, la carga, el espín y la vida media de las partículas.

[![Tabla de propiedades de leptones, bariones y otras partículas con sus referencias científicas.](catalogo.png)](catalogo.png)

## Partículas

### Choques en un gas

El simulador sigue 36 esferas en un recipiente cúbico. El selector de la izquierda indica que el cálculo se hizo con C++17. Las lecturas superiores muestran los choques, la deriva de energía y la presión media.

[![Simulación de esferas elásticas en tres dimensiones con controles de tiempo y motor C++17.](gas.png)](gas.png)

### Disco gravitatorio

En **Series y estadística** puedes observar cómo cambia el radio del disco y comprobar hasta qué punto se conservan la energía y el momento de sus 40 partículas.

[![Cuatro gráficos del disco gravitatorio con balance y deriva de energía, radio y conservación del momento.](gravedad.png)](gravedad.png)

## Dinámica y probabilidad

### Atractor de Lorenz

Dos estados iniciales separados por una perturbación de 10⁻⁴ evolucionan durante 30 unidades de tiempo. La lectura superior muestra la separación final entre sus trayectorias.

[![Atractor clásico de Lorenz con sus dos lóbulos, los parámetros del modelo y la separación final de estados.](lorenz.png)](lorenz.png)

### Probabilidad de superar un umbral

Con la semilla 42, el experimento estima en un 24,64 % la probabilidad de que la posición final supere 0,5 m. El gráfico inferior derecho muestra cómo cambia el intervalo de confianza al aumentar el número de realizaciones.

[![Mediana y percentiles, histograma, distribución conjunta de posición y velocidad e intervalo de Wilson para 5000 realizaciones.](probabilidad.png)](probabilidad.png)

## Geometría y grafos

### Área de un toro

La malla tiene 2401 vértices. Puedes cambiar el número de muestras por parámetro y comparar el área calculada con el valor analítico.

[![Toro con malla paramétrica, controles de ambos radios y comparación de áreas.](toro.png)](toro.png)

### Difusión en una retícula

La escala de color indica la cantidad que hay en cada uno de los 32 nodos. La deriva de la cantidad total permite comprobar la conservación durante el intercambio.

[![Red tridimensional con nodos conectados, escala de color y controles de reproducción.](difusion.png)](difusion.png)

## Fórmulas y datos

### Dispersión Compton

La pestaña **Fórmulas y precisión** relaciona la energía que pierde el fotón con la energía cinética que adquiere el electrón en una dispersión a 90°.

[![Ecuaciones de energía y momento, sección diferencial de Klein–Nishina y supuestos del modelo Compton.](compton.png)](compton.png)

### Resultados de una red de osciladores

En **Resultados** puedes consultar el desplazamiento de cada oscilador en el tiempo, copiar celdas o exportar el conjunto completo a CSV.

[![Tabla de 300 instantes con columnas de desplazamiento y opción de exportar los datos y la configuración.](resultados.png)](resultados.png)

---

Las capturas de Inicio, gas y resultados proceden del [ejecutable verificado en Windows](https://github.com/Lumarri/fisica-dinamica/actions/runs/49873125449). Las demás se tomaron con la misma [versión del programa de escritorio](https://github.com/Lumarri/fisica-dinamica/tree/0d22ec464dd92504e2c4acc04af8715529057b20) en Linux.
