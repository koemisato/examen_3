import csv
import ctypes
import json
import math
import os
from pathlib import Path


class TablaConsumo:
    def __init__(self, intervalos, nombres_equipos, matriz):
        if not intervalos or not nombres_equipos or not matriz:
            raise ValueError("La tabla no puede estar vacia.")
        n_filas = len(intervalos)
        n_cols = len(nombres_equipos)
        if len(matriz) != n_filas:
            raise ValueError("El numero de filas no coincide con los intervalos.")
        for fila in matriz:
            if len(fila) != n_cols:
                raise ValueError("Todas las filas deben tener la misma cantidad de equipos.")
            for val in fila:
                if not math.isfinite(val) or val < 0.0:
                    raise ValueError("Todas las potencias deben ser finitas y >= 0 W.")

        self.intervalos = list(intervalos)
        self.nombres_equipos = list(nombres_equipos)
        self.matriz = [[float(v) for v in fila] for fila in matriz]

    @property
    def n_filas(self):
        return len(self.intervalos)

    @property
    def n_cols(self):
        return len(self.nombres_equipos)

    @classmethod
    def desde_csv(cls, ruta_csv, delimitador=";"):
        ruta = Path(ruta_csv)
        if not ruta.exists():
            raise FileNotFoundError(f"No se encontro el archivo CSV: {ruta}")

        with ruta.open("r", encoding="utf-8-sig", newline="") as f:
            muestra = f.read(2048)
            if not muestra.strip():
                raise ValueError("El archivo CSV esta vacio.")
            f.seek(0)
            if ";" not in muestra and "," in muestra:
                delimitador = ","

            lector = csv.reader(f, delimiter=delimitador)
            filas_crudas = [fila for fila in lector if any(celda.strip() for celda in fila)]

        if len(filas_crudas) < 2:
            raise ValueError("El archivo CSV esta vacio o no tiene filas de datos.")

        encabezado = [c.strip() for c in filas_crudas[0]]
        if len(encabezado) < 2:
            raise ValueError("El CSV debe tener al menos la columna de intervalo y un equipo.")

        nombres_equipos = encabezado[1:]
        intervalos = []
        matriz = []

        for idx_linea, fila in enumerate(filas_crudas[1:], start=2):
            if len(fila) != len(encabezado):
                raise ValueError(f"Fila {idx_linea} incompleta o con columnas extra en CSV.")
            intervalos.append(fila[0].strip())
            valores_fila = []
            for celda in fila[1:]:
                texto = celda.strip().replace(",", ".")
                try:
                    val = float(texto)
                except ValueError as exc:
                    raise ValueError(f"Valor no numerico en la linea {idx_linea} del CSV.") from exc
                if not math.isfinite(val) or val < 0.0:
                    raise ValueError(f"Potencia invalida en la linea {idx_linea} del CSV.")
                valores_fila.append(val)
            matriz.append(valores_fila)

        return cls(intervalos, nombres_equipos, matriz)

    def _validar_indices_fila(self, indices):
        if len(indices) == 0:
            raise IndexError("Debe seleccionar al menos una fila.")
        for i in indices:
            if not isinstance(i, int) or isinstance(i, bool) or i < 0 or i >= self.n_filas:
                raise IndexError(f"Indice de fila fuera de rango: {i}")

    def _validar_indices_col(self, indices):
        if len(indices) == 0:
            raise IndexError("Debe seleccionar al menos una columna.")
        for j in indices:
            if not isinstance(j, int) or isinstance(j, bool) or j < 0 or j >= self.n_cols:
                raise IndexError(f"Indice de columna fuera de rango: {j}")

    def elemento(self, i, j):
        self._validar_indices_fila([i])
        self._validar_indices_col([j])
        return self.matriz[i][j]

    def fila(self, i):
        self._validar_indices_fila([i])
        return TablaConsumo([self.intervalos[i]], self.nombres_equipos, [self.matriz[i]])

    def columna(self, j):
        self._validar_indices_col([j])
        col = [[self.matriz[i][j]] for i in range(self.n_filas)]
        return TablaConsumo(self.intervalos, [self.nombres_equipos[j]], col)

    def corte(self, fila_ini, fila_fin, col_ini, col_fin):
        if (
            not isinstance(fila_ini, int)
            or not isinstance(fila_fin, int)
            or not isinstance(col_ini, int)
            or not isinstance(col_fin, int)
        ):
            raise IndexError("Los limites del corte deben ser enteros.")
        if fila_ini < 0 or fila_fin > self.n_filas or fila_ini >= fila_fin:
            raise IndexError("Rango de filas invalido en el corte.")
        if col_ini < 0 or col_fin > self.n_cols or col_ini >= col_fin:
            raise IndexError("Rango de columnas invalido en el corte.")

        nuevos_int = self.intervalos[fila_ini:fila_fin]
        nuevos_eq = self.nombres_equipos[col_ini:col_fin]
        nueva_mat = [self.matriz[i][col_ini:col_fin] for i in range(fila_ini, fila_fin)]
        return TablaConsumo(nuevos_int, nuevos_eq, nueva_mat)

    def seleccionar_indices(self, filas, columnas):
        self._validar_indices_fila(filas)
        self._validar_indices_col(columnas)
        nuevos_int = [self.intervalos[i] for i in filas]
        nuevos_eq = [self.nombres_equipos[j] for j in columnas]
        nueva_mat = [[self.matriz[i][j] for j in columnas] for i in filas]
        return TablaConsumo(nuevos_int, nuevos_eq, nueva_mat)

    def filtrar_mascara(self, mascara_filas, columnas=None):
        if len(mascara_filas) != self.n_filas:
            raise ValueError("La mascara booleana debe tener la misma longitud que las filas.")
        if any(not isinstance(b, bool) for b in mascara_filas):
            raise ValueError("La mascara solo puede contener valores booleanos.")
        filas_activas = [i for i, activo in enumerate(mascara_filas) if activo]
        if not filas_activas:
            raise ValueError("La mascara booleana dejo 0 filas seleccionadas.")
        cols = list(range(self.n_cols)) if columnas is None else list(columnas)
        return self.seleccionar_indices(filas_activas, cols)

    def calcular_con_nucleo(self, dt, tarifa, ruta_libreria=None):
        if not math.isfinite(dt) or dt <= 0.0:
            raise ValueError("El intervalo dt debe ser estrictamente positivo (> 0 h).")
        if not math.isfinite(tarifa) or tarifa < 0.0:
            raise ValueError("La tarifa debe ser mayor o igual que 0.")

        base_dir = Path(__file__).resolve().parent
        if ruta_libreria is None:
            nombre_lib = "nucleo.dll" if os.name == "nt" else "nucleo.so"
            ruta_lib = base_dir / nombre_lib
        else:
            ruta_lib = Path(ruta_libreria)

        if not ruta_lib.exists():
            raise FileNotFoundError(
                f"No se encontro la libreria C++ en {ruta_lib}. Compile nucleo.cpp como DLL primero."
            )

        lib = ctypes.CDLL(str(ruta_lib))
        lib.calcular_consumo_json.argtypes = [ctypes.c_char_p]
        lib.calcular_consumo_json.restype = ctypes.c_char_p

        payload = json.dumps({
            "dt": float(dt),
            "tarifa": float(tarifa),
            "matriz": self.matriz,
        }).encode("utf-8")

        respuesta_bytes = lib.calcular_consumo_json(payload)
        if not respuesta_bytes:
            raise RuntimeError("El nucleo C++ retorno una respuesta vacia.")

        resultado = json.loads(respuesta_bytes.decode("utf-8"))

        if not resultado.get("ok", False):
            raise ValueError(resultado.get("error", "Error desconocido en el nucleo C++."))

        resultado["intervalos"] = list(self.intervalos)
        resultado["equipos"] = list(self.nombres_equipos)
        return resultado
    