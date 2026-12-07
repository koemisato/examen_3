# Examen 3 - Analisis de Consumo Electrico y Tarificacion (C++ y Python)

## Integrantes
- Angel David Orozco Ceballos (`nucleo.cpp`)
- Valeria Mejia Silvia (`indexacion.py`)
- Michell Meliza Monroy Ganan (`interfaz.py`, `main.py`)
- Maria Jose Piamba Valencia (`datos_verificacion.csv`, `test_consumo.py`, `README.md`)

## Requisitos
- Compilador C++ (`g++` con soporte C++11 o superior)
- Python 3.9+ con `tkinter` y `matplotlib` (`pip install matplotlib`)

## Compilacion y Ejecucion
1. Compilar el nucleo de calculo en C++:
   `g++ -O2 nucleo.cpp -o nucleo.exe`
2. Ejecutar las pruebas unitarias:
   `py -m unittest -v test_consumo.py`
3. Iniciar la aplicacion grafica:
   `py main.py`