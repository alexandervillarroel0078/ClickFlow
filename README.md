# ClickFlow — Calibrador de clics

Herramienta de escritorio en Python para **grabar una secuencia de clics en pantalla y repetirla** de forma automática. Sirve para automatizar tareas repetitivas en el navegador u otras aplicaciones (por ejemplo, pulsar varios botones en orden muchas veces).

Cada paso guarda la posición del mouse y una pequeña foto del botón. Antes de hacer clic, el programa puede comprobar que el botón sigue en pantalla y, si no aparece, se detiene sin hacer clic.

## Requisitos

- Python 3.8 o superior (con Tkinter, que viene incluido en Windows)
- Dependencias:

```bash
pip install pyautogui opencv-python pillow
```

(`numpy` se instala junto con `opencv-python`.)

## Uso

```bash
python calibrador_clics.py
```

Se abre una ventana que siempre queda por encima de las demás.

### 1. Grabar los pasos

1. Escribe un **nombre** para el paso y los **segundos de espera** después del clic.
2. Marca **Verificar por imagen** si quieres que, al ejecutar, compruebe que el botón está en pantalla antes de pulsarlo.
3. Pulsa **Agregar paso**. Tienes 8 segundos para poner el mouse sobre el botón y dejarlo quieto.
4. El programa guarda la posición y toma una foto del botón.

Repite para cada clic de la secuencia.

### 2. Editar la lista

| Botón | Qué hace |
|---|---|
| Recalibrar | Vuelve a capturar la posición y la foto del paso seleccionado |
| Aplicar cambios | Guarda el nombre, la espera y la verificación editados del paso seleccionado |
| Subir / Bajar | Cambia el orden del paso |
| Quitar | Elimina el paso |
| Ver puntos | Muestra durante 5 segundos un marcador rojo numerado donde se hará cada clic |

Los cambios se guardan solos en `calibracion/pasos.json` y se cargan al volver a abrir el programa.

### 3. Ejecutar

- **Simular (sin clics):** recorre los pasos una vez moviendo el mouse, sin pulsar nada. Útil para revisar la secuencia.
- **INICIAR:** pide confirmación y ejecuta la secuencia el número de **repeticiones** indicado.

Antes de empezar hay 4 segundos para dejar visible la ventana con la que se va a trabajar.

### Detener

Lleva el mouse a la **esquina superior izquierda** de la pantalla. Es la parada de emergencia de PyAutoGUI y funciona en cualquier momento de la ejecución.

## Cómo funciona la verificación por imagen

Cuando un paso tiene la verificación activa, durante hasta 4 segundos el programa busca la foto del botón en una zona de unos 500 × 600 píxeles alrededor de la posición grabada. Si encuentra una coincidencia de al menos el 95 %, hace clic en el lugar donde la encontró, aunque el botón se haya movido un poco. Si no la encuentra, se detiene e indica cuántas repeticiones completó.

Estos valores se pueden ajustar al principio de [calibrador_clics.py](calibrador_clics.py):

| Constante | Valor | Significado |
|---|---|---|
| `PARECIDO` | `0.95` | Parecido mínimo (0 a 1) para dar el botón por encontrado |
| `ANCHO`, `ALTO` | `110`, `24` | Tamaño en píxeles de la foto que se toma de cada botón |

## Estructura

```
ClickFlow/
├── calibrador_clics.py   # programa principal
└── calibracion/          # se crea solo; no se sube al repositorio
    ├── pasos.json        # lista de pasos grabados
    └── img_*.png         # fotos de los botones
```

## Advertencias

- Las posiciones dependen de la resolución, el escalado de Windows y la posición de las ventanas. Si cambia alguno de ellos, recalibra los pasos.
- No muevas ni tapes las ventanas mientras se ejecuta.
- Prueba primero con **Simular** antes de ejecutar acciones que no se puedan deshacer.
