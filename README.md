# Viga por comando de voz

Automatización de la creación de vigas paramétricas y su documentación respectiva mediante comandos de voz con Python.

## Versión de Python usada

* Python `3.9.13`

## Creación de entorno virtual e instalación de librerías

Crear entorno virtual:

```bash
python -m venv <nombre-entorno>
```

O mediante **Python Launcher**:

```bash
py -3.9 -m venv <nombre-entorno>
```

Activar entorno virtual:

```bash
.\<nombre-entorno>\Scripts\Activate.ps1
```

Instalar las librerías necesarias para ejecutar el programa:

```bash
pip install -r requirements.txt
```

## Ejecutar el programa

El entorno virtual debe estar activo para ejecutar el archivo:

```bash
python as_spanbemas.py
```

Ejemplo de instrucciones a utilizar:

```plaintext
computadora dibuja una viga de 4 tramos

- la longitud del tramo uno es de 2.2 metros
- la longitud del tramo dos es de 3.2 metros
- la longitud del tramo tres es de 2.5 metros
- la longitud del tramo cuatro es de 3 metros
- la carga distribuida es de 400

- el apoyo en el extremo derecho es empotrado
- el apoyo en el extremo izquierdo es empotrado
- el apoyo en ambos extremos es empotrado

----

- muestrame las reacciones en los apoyos
- muestrame el diagrama de momentos flectores
- muestrame el diagrama de fuerzas cortantes
- muestrame la deformada de la viga
- genera el reporte
- Finaliza el programa
```

Desactivar entorno virtual:

```bash
deactivate
```