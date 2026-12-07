import unittest
from pathlib import Path
from indexacion import TablaConsumo


class TestConsumoElectrico(unittest.TestCase):
    def setUp(self):
        ruta_csv = Path(__file__).resolve().parent / "datos_verificacion.csv"
        self.tabla = TablaConsumo.desde_csv(ruta_csv)

    def test_1_caso_base_completo(self):
        res = self.tabla.calcular_con_nucleo(dt=1.0, tarifa=800.0)
        self.assertAlmostEqual(res["energias_equipos_kwh"][0], 0.4, places=6)
        self.assertAlmostEqual(res["energias_equipos_kwh"][1], 0.6, places=6)
        self.assertAlmostEqual(res["energias_equipos_kwh"][2], 0.2, places=6)
        self.assertAlmostEqual(res["energia_total_kwh"], 1.2, places=6)
        self.assertAlmostEqual(res["costo_cop"], 960.0, places=6)
        self.assertEqual(res["potencia_intervalo_w"], [300.0, 350.0, 400.0, 150.0])

    def test_2_corte_parcial(self):
        sub = self.tabla.corte(1, 3, 0, 2)
        res = sub.calcular_con_nucleo(dt=0.5, tarifa=1000.0)
        self.assertAlmostEqual(res["energias_equipos_kwh"][0], 0.1, places=6)
        self.assertAlmostEqual(res["energias_equipos_kwh"][1], 0.2, places=6)
        self.assertAlmostEqual(res["energia_total_kwh"], 0.3, places=6)
        self.assertAlmostEqual(res["costo_cop"], 300.0, places=6)

    def test_3_indices_explicitos(self):
        sub = self.tabla.seleccionar_indices([0, 3], [1, 2])
        res = sub.calcular_con_nucleo(dt=1.0, tarifa=500.0)
        self.assertAlmostEqual(res["energias_equipos_kwh"][0], 0.2, places=6)
        self.assertAlmostEqual(res["energias_equipos_kwh"][1], 0.05, places=6)
        self.assertAlmostEqual(res["energia_total_kwh"], 0.25, places=6)
        self.assertAlmostEqual(res["costo_cop"], 125.0, places=6)

    def test_4_mascara_booleana(self):
        mascara = [sum(fila) >= 350.0 for fila in self.tabla.matriz]
        sub = self.tabla.filtrar_mascara(mascara)
        res = sub.calcular_con_nucleo(dt=1.0, tarifa=800.0)
        self.assertEqual(sub.intervalos, ["1", "2"])
        self.assertAlmostEqual(res["energia_total_kwh"], 0.75, places=6)
        self.assertAlmostEqual(res["costo_cop"], 600.0, places=6)

    def test_5_intervalo_dt_no_positivo(self):
        with self.assertRaises(ValueError):
            self.tabla.calcular_con_nucleo(dt=0.0, tarifa=800.0)
        with self.assertRaises(ValueError):
            self.tabla.calcular_con_nucleo(dt=-0.5, tarifa=800.0)

    def test_6_potencia_negativa_y_tarifa_negativa(self):
        with self.assertRaises(ValueError):
            TablaConsumo(["0"], ["Eq1"], [[-50.0]])
        with self.assertRaises(ValueError):
            self.tabla.calcular_con_nucleo(dt=1.0, tarifa=-100.0)

    def test_7_indices_fuera_de_rango_y_seleccion_vacia(self):
        with self.assertRaises(IndexError):
            self.tabla.elemento(10, 0)
        with self.assertRaises(IndexError):
            self.tabla.seleccionar_indices([], [0])
        with self.assertRaises(ValueError):
            self.tabla.filtrar_mascara([False, False, False, False])


if __name__ == "__main__":
    unittest.main()